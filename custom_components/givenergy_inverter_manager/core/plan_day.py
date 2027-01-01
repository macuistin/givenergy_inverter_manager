"""
plan_day.py - price a store plan the saved options cannot hold, one day at a time.

The saved options describe one set of rates for every day. A plan with weekday or seasonal
rates, or with charges and taxes the options have no key for, is kept whole instead. Each day
the options are worked out from it: the all-in price of each time of that day, and the all-in
standing charge. Everything that reads the options then works unchanged.

The plan applies only while the saved rates are still the ones it wrote when it was picked, so a
hand edit by any route takes over without the plan having to be removed.

Pure Python. The tariff maths is the library's.
"""

from __future__ import annotations

import json
from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal
from functools import lru_cache
from typing import Any

from utility_tariffs_lib.tariff import (
    PriceSlot,
    TariffDefinition,
    parse_definition,
    price_curve,
    standing_charge_per_day,
)
from utility_tariffs_lib.tariff.definition_parse import (
    connected_loads,
    demand_windows,
    priced_by_usage,
)
from utility_tariffs_lib.tariff.price_series import export_series_names, series_names

from ..conf import (
    CONF_BASE_RATE,
    CONF_BASE_RATE_NAME,
    CONF_CURRENCY,
    CONF_DISCOUNT_RATE,
    CONF_EXPORT_RATE,
    CONF_PSO_LEVY,
    CONF_RATE_PERIODS,
    CONF_STANDING_CHARGE,
    CONF_TARIFF_PLAN,
    CONF_VAT_INCLUDED,
    CONF_VAT_RATE,
)
from .tariff_source import MAX_TIMED_RATES

# The keys `day_options` writes. The export rate is left out by a plan that pays nothing for it.
PLAN_KEYS = (
    CONF_BASE_RATE,
    CONF_BASE_RATE_NAME,
    CONF_RATE_PERIODS,
    CONF_STANDING_CHARGE,
    CONF_PSO_LEVY,
    CONF_VAT_RATE,
    CONF_VAT_INCLUDED,
    CONF_DISCOUNT_RATE,
    CONF_CURRENCY,
    CONF_EXPORT_RATE,
)
PLAN_DOCUMENT = "document"
PLAN_PICKED_ON = "picked_on"
_PLACES = 6
_MINUTES_PER_DAY = 24 * 60
# One week of each month of a year covers every weekday and season a plan can name.
_PROBE_START = date(2030, 1, 1)
_PROBE_DAYS = 7


@dataclass(frozen=True)
class _Run:
    """One stretch of a day at one price, in minutes from midnight."""

    name: str
    price: float
    start: int
    end: int


def _runs(slots: tuple[PriceSlot, ...], midnight: datetime) -> list[_Run]:
    return [
        _Run(
            slot.import_band,
            round(float(slot.import_price), _PLACES),
            int((slot.start - midnight).total_seconds()) // 60,
            int((slot.end - midnight).total_seconds()) // 60,
        )
        for slot in slots
    ]


def _day_slots(definition: TariffDefinition, on: date) -> tuple[tuple[PriceSlot, ...], datetime]:
    # The plan's zones are clock times, so a zone with no clock changes reads them as they are.
    midnight = datetime.combine(on, time(), UTC)
    return price_curve(definition, midnight, midnight + timedelta(days=1)), midnight


def _base_of(runs: list[_Run]) -> tuple[str, float]:
    """The price that covers most of the day. On a tie, the dearer one."""
    minutes: Counter[tuple[str, float]] = Counter()
    for run in runs:
        minutes[run.name, run.price] += run.end - run.start
    return max(minutes, key=lambda key: (minutes[key], key[1]))


def _clock(minute: int) -> str:
    hour, part = divmod(minute % _MINUTES_PER_DAY, 60)
    return f"{hour:02d}:{part:02d}"


def _timed(runs: list[_Run]) -> list[dict[str, Any]]:
    """The runs that are not the base price, a run over midnight joined into one."""
    base = _base_of(runs)
    timed = [run for run in runs if (run.name, run.price) != base]
    if len(timed) > 1:
        first, last = timed[0], timed[-1]
        over_midnight = first.start == 0 and last.end == _MINUTES_PER_DAY
        if over_midnight and (first.name, first.price) == (last.name, last.price):
            timed = [*timed[1:-1], _Run(last.name, last.price, last.start, first.end)]
    return [
        {"name": run.name, "rate": run.price, "start": _clock(run.start), "end": _clock(run.end)}
        for run in timed
    ]


def day_options(definition: TariffDefinition, on: date) -> dict[str, Any]:
    """The tariff options that price *definition* on one day.

    Every price already holds its taxes, levies and discounts, and so does the standing charge.
    A plan that pays nothing for export leaves the export rate alone, so a typed one stays.
    """
    slots, midnight = _day_slots(definition, on)
    runs = _runs(slots, midnight)
    base_name, base_price = _base_of(runs)
    options: dict[str, Any] = {
        CONF_BASE_RATE: base_price,
        CONF_BASE_RATE_NAME: base_name,
        CONF_RATE_PERIODS: _timed(runs),
        CONF_STANDING_CHARGE: round(float(standing_charge_per_day(definition)), _PLACES),
        CONF_PSO_LEVY: 0.0,
        CONF_VAT_RATE: 0.0,
        CONF_VAT_INCLUDED: False,
        CONF_DISCOUNT_RATE: 0.0,
        CONF_CURRENCY: definition.currency,
    }
    export = round(float(slots[0].export_price), _PLACES)
    if export > 0:
        options[CONF_EXPORT_RATE] = export
    return options


def _probe_days() -> list[date]:
    return [
        date(_PROBE_START.year, month, 1) + timedelta(days=day)
        for month in range(1, 13)
        for day in range(_PROBE_DAYS)
    ]


def _shape_reason(definition: TariffDefinition) -> str | None:
    """Why no day of the plan can be priced on its own, or None."""
    total = definition.total
    zones = definition.import_prices.zones
    if priced_by_usage(total):
        return "the price depends on how much you have used"
    if series_names(definition) or export_series_names(definition):
        return "the price follows a market price that changes every day"
    if demand_windows(total) or connected_loads(total):
        return "it charges for the power you draw, not only the energy"
    if any(zone.holidays_as_weekend or zone.holidays_as_sunday for zone in zones):
        return "it has public holiday rates"
    if any(zone.events or zone.months_by_bill for zone in zones):
        return "its rates follow announced events or the month of the bill"
    return None


def _day_reason(definition: TariffDefinition, on: date) -> str | None:
    slots, midnight = _day_slots(definition, on)
    if len({slot.export_price for slot in slots}) > 1:
        return "the export price changes by time of day"
    if any(slot.import_price < Decimal(0) for slot in slots):
        return "a price goes below zero"
    if len(_timed(_runs(slots, midnight))) > MAX_TIMED_RATES:
        return f"it has more than {MAX_TIMED_RATES} timed rates in a day"
    return None


def day_view_reason(definition: TariffDefinition) -> str | None:
    """Why the plan cannot be kept and priced day by day, or None when it can."""
    try:
        return _shape_reason(definition) or next(
            filter(None, (_day_reason(definition, day) for day in _probe_days())), None
        )
    except ValueError:  # the library's error for a plan it cannot price with nothing else given
        return "it needs figures the store does not hold"


@lru_cache(maxsize=8)
def _cached_options(document: str, on: date) -> str:
    return json.dumps(day_options(parse_definition(json.loads(document)), on))


def _options_of(plan: Mapping[str, Any], on: date) -> dict[str, Any]:
    document = json.dumps(plan[PLAN_DOCUMENT], sort_keys=True)
    options: dict[str, Any] = json.loads(_cached_options(document, on))
    return options


def plan_record(document: Mapping[str, Any], on: date) -> dict[str, Any]:
    """What is saved with the options so the plan can be priced again with no network."""
    return {PLAN_DOCUMENT: dict(document), PLAN_PICKED_ON: on.isoformat()}


def plan_applies(cfg: Mapping[str, Any]) -> bool:
    """True while the saved rates are still the ones the kept plan wrote."""
    plan = cfg.get(CONF_TARIFF_PLAN)
    if not plan:
        return False
    written = _options_of(plan, date.fromisoformat(plan[PLAN_PICKED_ON]))
    return all(cfg.get(key) == value for key, value in written.items())


def on_plan_day(cfg: dict[str, Any], on: date) -> dict[str, Any]:
    """*cfg* with the prices of the kept plan on *on*. *cfg* itself when no plan applies."""
    if not plan_applies(cfg):
        return cfg
    return {**cfg, **_options_of(cfg[CONF_TARIFF_PLAN], on)}
