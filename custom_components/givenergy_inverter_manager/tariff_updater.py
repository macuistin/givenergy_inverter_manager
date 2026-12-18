"""
tariff_updater.py - keeps a tariff chosen from the store up to date.

Once a day, shortly after midnight, and once at start-up, the saved tariff is read from the store
again (`core/tariff_update.py` decides what that means). A newer revision in force is copied into
the saved options whole. The check runs after the midnight reset (00:00:00), which prices the day
that just ended from the saved options, so the old revision prices that day.

Nothing leaves the install except the static file paths of the followed tariff. A store that cannot
be read changes nothing and raises nothing: the saved rates keep working.
"""

from __future__ import annotations

import logging
from datetime import date, timedelta
from typing import TYPE_CHECKING, Any

from .conf import CONF_BILL_START_DAY, CONF_TARIFF_SOURCE
from .config_helpers import effective_config
from .core.tariff_update import Outcome, UpdateDecision, decide, ended, follows_store, moved
from .repairs import (
    async_create_tariff_needs_attention_issue,
    async_create_tariff_update_available_issue,
    async_delete_tariff_update_issues,
)
from .tariff_store import StoreError, TariffStoreAccess

if TYPE_CHECKING:
    from homeassistant.config_entries import ConfigEntry
    from homeassistant.core import HomeAssistant

_LOG = logging.getLogger(__name__)
NOTIFICATION_PREFIX = "givenergy_inverter_manager_tariff_updated"
UPDATE_HOUR = 0
UPDATE_MINUTE = 5  # after the midnight reset has priced the finished day
STORE_ERRORS = (StoreError, OSError, ValueError, KeyError, TypeError)


async def _read_decision(
    store: TariffStoreAccess, cfg: dict[str, Any], today: date
) -> UpdateDecision | None:
    """What the store says about the followed tariff, or None when it could not be read."""
    record = cfg[CONF_TARIFF_SOURCE]
    where = (record["country"], record["provider"], record["tariff"])
    try:
        listed = await store.async_tariffs(where[0], where[1], today)
    except STORE_ERRORS as err:
        _LOG.debug("The tariff store could not be read: %s", err)
        return None
    if where[2] not in listed:
        return await _follow_successor(store, cfg, today) or ended(record)
    try:
        definition = await store.async_definition(*where, today, area=record["area"])
    except STORE_ERRORS as err:
        _LOG.debug("The followed tariff could not be read: %s", err)
        return None
    return decide(record, definition, cfg, int(cfg.get(CONF_BILL_START_DAY, 1)))


MAX_HOPS = 5  # plans followed from the ended one, so a loop in the store cannot run on


async def _follow_successor(
    store: TariffStoreAccess, cfg: dict[str, Any], today: date
) -> UpdateDecision | None:
    """The move to the plan in force that took over from the ended one, or None when there is
    none, or when no area of it is certain to fit. The store names the successor, never a guess."""
    record = cfg[CONF_TARIFF_SOURCE]
    country, here = record["country"], (record["provider"], record["tariff"])
    seen = {here}
    try:
        for _ in range(MAX_HOPS):
            target = await store.async_replaced_by(country, *here)
            first_day = await store.async_last_day(country, *here)
            if target is None or target in seen or first_day is None:
                return None
            seen.add(target)
            listed = await store.async_tariffs(country, target[0], today)
            if target[1] not in listed:
                here = target
                continue
            area = await _area_after(store, record, (here, target), first_day)
            if area is None:
                return None
            definition = await store.async_definition(country, *target, today, area=area)
            picked = {"provider": target[0], "tariff": target[1], "area": area}
            return moved(record, picked, definition, cfg, int(cfg.get(CONF_BILL_START_DAY, 1)))
    except STORE_ERRORS as err:
        _LOG.debug("The plan that took over could not be read: %s", err)
    return None


async def _area_after(
    store: TariffStoreAccess,
    record: dict[str, Any],
    route: tuple[tuple[str, str], tuple[str, str]],
    first_day: date,
) -> str | None:
    """The area of the new plan that fits the household, or None when none is certain."""
    country, (here, target) = record["country"], route
    areas = await store.async_areas(country, *target, first_day)
    if len(areas) == 1:
        return next(iter(areas))
    old = await store.async_definition(
        country, *here, first_day - timedelta(days=1), area=record["area"]
    )
    if old.region is None:
        return None
    return await store.async_area_for_region(country, *target, first_day, old.region)


def _announce_update(hass: HomeAssistant, entry: ConfigEntry, decision: UpdateDecision) -> None:
    from homeassistant.components import persistent_notification  # noqa: PLC0415

    record, corrected, replaced = decision.record, decision.corrected, decision.replaced
    label = f"{record['provider_name']} {record['name']}"
    if replaced:
        text = (
            f"{replaced} has ended. {label} took over from {record['effective_from']}. "
            "Your saved rates now use it. Undo puts the old plan back."
        )
    elif corrected:
        text = (
            f"The tariff store corrected the prices of {label} from {record['effective_from']}. "
            "Your saved rates now use the corrected prices. Costs already counted keep the "
            "prices they were counted with."
        )
    else:
        text = (
            f"{label} has new prices from {record['effective_from']}. "
            "Your saved rates now use them."
        )
    persistent_notification.async_create(
        hass,
        text,
        title="Tariff prices updated",
        notification_id=f"{NOTIFICATION_PREFIX}_{entry.entry_id}",
    )


def _apply(hass: HomeAssistant, entry: ConfigEntry, decision: UpdateDecision) -> None:
    options = {**entry.options, **decision.options, CONF_TARIFF_SOURCE: decision.record}
    hass.config_entries.async_update_entry(entry, options=options)
    _announce_update(hass, entry, decision)
    _LOG.info("Applied the new tariff prices from %s", decision.record["effective_from"])


def _label(record: dict[str, Any]) -> str:
    return f"{record['provider_name']} {record['name']}"


def _show(hass: HomeAssistant, entry: ConfigEntry, decision: UpdateDecision) -> None:
    record = effective_config(entry)[CONF_TARIFF_SOURCE]
    if decision.outcome is Outcome.APPLY:
        async_delete_tariff_update_issues(hass)
        _apply(hass, entry, decision)
    elif decision.outcome is Outcome.OFFER:
        async_create_tariff_update_available_issue(
            hass, _label(record), decision.record["effective_from"]
        )
    elif decision.outcome is Outcome.ATTENTION:
        async_create_tariff_needs_attention_issue(
            hass, _label(record), "; ".join(decision.reasons)
        )
    else:
        async_delete_tariff_update_issues(hass)


async def async_check_tariff(
    hass: HomeAssistant, entry: ConfigEntry, store: TariffStoreAccess, today: date
) -> UpdateDecision | None:
    """Look at the store once and act. Returns what was decided, None when nothing was read."""
    cfg = effective_config(entry)
    if not follows_store(cfg.get(CONF_TARIFF_SOURCE)):
        async_delete_tariff_update_issues(hass)
        return None
    await store.async_refresh()
    decision = await _read_decision(store, cfg, today)
    if decision is not None:
        _show(hass, entry, decision)
    return decision


def _check_task(hass: HomeAssistant, entry: ConfigEntry) -> None:
    from homeassistant.util import dt as dt_util  # noqa: PLC0415

    async def check() -> None:
        await async_check_tariff(hass, entry, TariffStoreAccess(hass), dt_util.now().date())

    entry.async_create_background_task(hass, check(), "givenergy tariff update")


def async_check_tariff_at_start(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Look once now. Called after the update listener exists, so a new price reloads the entry."""
    _check_task(hass, entry)


def async_track_daily_tariff_check(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Look every day at 00:05 local time, until the entry unloads.

    Registered with the coordinator's other timers, so it is cancelled the same way.
    """
    from homeassistant.core import callback  # noqa: PLC0415
    from homeassistant.helpers.event import async_track_time_change  # noqa: PLC0415

    @callback
    def daily(_now: object) -> None:
        _check_task(hass, entry)

    entry.async_on_unload(
        async_track_time_change(hass, daily, hour=UPDATE_HOUR, minute=UPDATE_MINUTE, second=0)
    )
