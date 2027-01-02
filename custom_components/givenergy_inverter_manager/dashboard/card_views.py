"""
card_views.py - the dashboard drawn by the integration's own card.

Each tab, and the Settings, Hot water and EV charger sub-views, is a panel view holding one card
(frontend/card/). The card config names the entities the card reads, taken from the entity
registry, so a renamed entity is still found. An optional device that is absent is named by the ID
it will get, and the card leaves it out until it has a state. The Shadow tariffs sub-view is the
standard one, which the card links to.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from homeassistant.util import dt as dt_util

from ..const import IMMERSION_SWITCH_COOLDOWN_MINUTES
from ..core.tariff import build_tariff, tariff_in_force
from .templates import tariff_table
from .views import (
    SUB_EV,
    SUB_IMMERSION,
    SUB_SETTINGS,
    SUB_SHADOW,
    TAB_VIEWS,
    Builder,
)

CARD_TYPE = "custom:givenergy-manager-card"
SUB_DEVICES = "devices"

_KEPT_OF_A_VIEW = frozenset({"title", "path", "icon", "subview", "back_path", "visible"})

# Unique ID suffixes the card reads of entities every install has.
_OWN = (
    "solar_power",
    "battery_power",
    "battery_soc",
    "grid_power",
    "house_load",
    "solar_today",
    "house_kwh_today",
    "import_today",
    "export_today",
    "grid_to_battery_today",
    "battery_discharge_kwh_today",
    "import_cost_today",
    "export_earnings_today",
    "house_cost_today",
    "cost_without_solar_today",
    "self_sufficiency",
    "solar_share",
    "self_consumption",
    "charge_plan",
    "overnight_charge_target",
    "overnight_charge_window",
    "overnight_charge_cost",
    "overnight_charge_reason",
    "estimated_soc_at_sunrise",
    "estimated_soc_at_sunrise_with_charge",
    "night_survival_confidence",
    "charge_target_override_enabled",
    "charge_target_override",
    "skip_charge_override",
    "cheap_rate_floor_soc",
    "battery_cycles",
    "battery_remaining_life",
    "days_since_full_charge",
    "accrued_bill",
    "projected_bill",
    "days_remaining_in_period",
    "bill_without_solar",
    "bill_audit",
    "previous_bill_audit",
    "plan_rank",
    "import_cost_this_month",
    "export_earnings_this_month",
    "avg_import_rate_this_month",
    "tomorrow_outlook",
    "tariff_in_use",
    "dry_run_active",
    "charge_target_conflict",
    "setup_progress",
    "active_repairs",
)


def _device_entities(builder: Builder) -> dict[str, str | None]:
    """The entities of optional devices, by the key the card knows them by."""
    lookups: tuple[tuple[Callable[[str], str | None], tuple[str, ...]], ...] = (
        (
            builder.immersion,
            (
                "immersion_power",
                "immersion_today",
                "immersion_cost_today",
                "immersion_savings_today",
                "immersion_run_limit",
            ),
        ),
        (builder.water_sensor, ("immersion_water_temperature",)),
        (
            builder.ev,
            (
                "ev_charger_state",
                "ev_charging_source",
                "ev_solar_surplus_available",
                "ev_protection_reason",
                "ev_session_energy",
                "ev_session_cost",
                "ev_charging_plan",
                "ev_charging_window",
                "zappi_today",
                "zappi_cost_today",
            ),
        ),
        (
            builder.car,
            ("car_plug_status", "car_battery_level", "car_charging_power", "car_at_home"),
        ),
        (
            builder.alt_heat_advice,
            (
                "water_heating_cheapest_source",
                "water_heating_ready_by_trigger",
                "water_heating_low_water_trigger",
            ),
        ),
    )
    found = {suffix: look_up(suffix) for look_up, suffixes in lookups for suffix in suffixes}
    found["immersion_divert_reason"] = builder.entity("immersion_divert_reason")
    found["inverter_temperature"] = builder.inverter_temp("inverter_temperature")
    found["ev_power"] = builder.ev_power()
    found["immersion_lower_water_temperature"] = builder.lower_water_sensor()
    return found


def _control_entities(builder: Builder) -> dict[str, str | None]:
    """The switches, numbers and times of the Settings page."""
    lookups: tuple[tuple[Callable[[str], str | None], tuple[str, ...]], ...] = (
        (
            builder.entity,
            (
                "charge_target_override_enabled",
                "charge_target_override",
                "skip_charge_override",
                "cheap_rate_floor_soc",
                "skip_charge_soc_threshold_pct",
                "forecast_conservatism",
                "charge_replan",
                "dry_run",
                "verbose_logging",
            ),
        ),
        (
            builder.immersion,
            (
                "auto_immersion",
                "immersion_managed",
                "surplus_divert_soc_pct",
                "surplus_divert_min_power_w",
            ),
        ),
        (
            builder.thermostat,
            (
                "immersion_schedule",
                "immersion_target_temp",
                "immersion_min_temp",
                "immersion_hysteresis",
            ),
        ),
        (
            builder.ev,
            ("ev_charge_now", "ev_pause", "ev_hold_battery", "ev_start_time", "ev_end_time"),
        ),
    )
    return {suffix: look_up(suffix) for look_up, suffixes in lookups for suffix in suffixes}


def _entities(builder: Builder) -> dict[str, str]:
    found = {suffix: builder.entity(suffix) for suffix in _OWN}
    found.update(_device_entities(builder))
    found.update(_control_entities(builder))
    return {key: entity_id for key, entity_id in found.items() if entity_id}


def _paths(builder: Builder) -> dict[str, str]:
    """The views the card can link to: every tab, and each sub-view that holds cards."""
    paths = {spec.path: spec.path for spec in TAB_VIEWS}
    keys = {
        "immersion": SUB_IMMERSION,
        "ev": SUB_EV,
        "shadow-tariffs": SUB_SHADOW,
        "settings": SUB_SETTINGS,
    }
    paths.update({key: path for key, path in keys.items() if builder.has_subview(path)})
    paths[SUB_DEVICES] = SUB_DEVICES  # only the card has this page, and everyone may see it
    return paths


def _card_config(builder: Builder) -> dict[str, Any]:
    config: dict[str, Any] = {
        "type": CARD_TYPE,
        "symbol": builder.symbol,
        "cooldown_minutes": IMMERSION_SWITCH_COOLDOWN_MINUTES,
        "entities": _entities(builder),
        "paths": _paths(builder),
    }
    optional = {
        "forecast": builder.forecast,
        "today_forecast": builder.today_forecast,
        "weather": builder.weather,
    }
    config.update({key: value for key, value in optional.items() if value})
    if "tariff_in_use" not in config["entities"]:
        # Without the report sensor the rates are written in, and a tariff change shows the
        # out-of-date repair, as on the standard cards.
        rates = tariff_in_force(builder.cfg, dt_util.now().date())
        config["tariff"] = tariff_table(build_tariff(rates), builder.cfg)
    return config


def card_tabs(builder: Builder) -> list[dict[str, Any]]:
    """A panel view for each tab. Call after the sub-views are built.

    The card draws its own tab row, so every view but the first is a sub-view of it and the
    bar at the top does not repeat the row.
    """
    config = _card_config(builder)
    first = TAB_VIEWS[0].path
    views = []
    for spec in TAB_VIEWS:
        view: dict[str, Any] = {
            "title": spec.title,
            "path": spec.path,
            "icon": spec.icon,
            "type": "panel",
            "cards": [{**config, "page": spec.path}],
        }
        if spec.path != first:
            view.update(subview=True, back_path=first)
        views.append(view)
    return views


def devices_page(builder: Builder) -> dict[str, Any]:
    """What each device cost. Only the card draws it, so it has no standard view to keep."""
    return {
        "title": "Devices",
        "path": SUB_DEVICES,
        "icon": "mdi:power-socket-eu",
        "subview": True,
        "back_path": TAB_VIEWS[0].path,
        "type": "panel",
        "cards": [{**_card_config(builder), "page": SUB_DEVICES}],
    }


def card_page(builder: Builder, standard: dict[str, Any]) -> dict[str, Any]:
    """A sub-view drawn by the card. It keeps who may see the standard one."""
    view = {key: value for key, value in standard.items() if key in _KEPT_OF_A_VIEW}
    card = {**_card_config(builder), "page": standard["path"]}
    return {**view, "type": "panel", "cards": [card]}
