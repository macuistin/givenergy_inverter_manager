"""What each device cost, worked out from the half-hourly history and the saved rates."""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import pytest
from utility_tariffs_lib.tariff.slot_history import SlotHistory
from utility_tariffs_lib.tariff.slots import SlotEnergy

from custom_components.givenergy_inverter_manager.core.device_book import (
    Battery,
    Rates,
    Span,
    day_prices,
    device_costs,
    home_days,
)

TZ = ZoneInfo("Europe/Dublin")
DAY = date(2031, 3, 12)
CFG = {
    "base_rate": 0.30,
    "base_rate_name": "Day",
    "export_rate": 0.2,
    "rate_periods": [{"name": "Night", "rate": 0.10, "start": "23:00", "end": "08:00"}],
    "standing_charge_per_day": 1.0,
    "pso_levy_per_month": 0.0,
    "vat_rate": 0.0,
    "discount_rate": 0.0,
    "bill_start_day": 31,
}
RATES = Rates(CFG, "Europe/Dublin")


def _at(hour: int, day: date = DAY) -> datetime:
    return datetime(day.year, day.month, day.day, hour, tzinfo=TZ)


def _history(*uses: tuple[int, dict[str, float], dict[str, float]]) -> SlotHistory:
    """A history with each *use* booked in the half hour from its hour: (hour, flows, loads)."""
    history = SlotHistory(TZ)
    for hour, flows, loads in uses:
        start = _at(hour).astimezone(timezone.utc)
        history.record(SlotEnergy(flows=flows, loads=loads), start, start + timedelta(minutes=30))
    return history


def _costs(history: SlotHistory, hours, inside=None, span=None):
    days = home_days(history.between(date.min, date.max), RATES, Battery(None))
    return device_costs(days, span or Span(DAY, DAY), hours, inside or {})


def _utc(hour: int) -> datetime:
    return _at(hour).astimezone(timezone.utc)


def test_each_half_hour_is_priced_with_the_rate_in_force_then():
    day = _history((10, {}, {})).get(DAY)
    prices = day_prices(RATES, day).paid
    assert prices[0] == pytest.approx(0.10)
    assert prices[20] == pytest.approx(0.30)


def test_the_price_includes_vat():
    day = _history((10, {}, {})).get(DAY)
    prices = day_prices(Rates({**CFG, "vat_rate": 9.0}, "Europe/Dublin"), day).paid
    assert prices[20] == pytest.approx(0.327)


def test_a_dated_rate_change_prices_only_the_days_from_its_date():
    change = {
        "effective": "2031-03-13",
        "base_rate": 0.40,
        "base_rate_name": "Day",
        "export_rate": 0.2,
        "rate_periods": [],
    }
    rates = Rates({**CFG, "tariff_changes": [change]}, "Europe/Dublin")
    day = _history((10, {}, {})).get(DAY)
    assert day_prices(rates, day).paid[20] == pytest.approx(0.30)


def test_a_device_pays_for_what_it_used_and_the_rest_of_the_home_pays_the_rest():
    history = _history((10, {"import": 2.0}, {"house": 2.0}))
    found = _costs(history, {"sensor.washer": {_utc(10): 0.5}})
    assert found["cost"] == pytest.approx(0.60)
    washer = found["devices"][0]
    assert (washer["id"], washer["kwh"], washer["cost"]) == ("sensor.washer", 0.5, 0.15)
    assert found["rest"]["cost"] == pytest.approx(0.45)
    assert washer["sources"] == [{"from": "grid_dear", "kwh": 0.5, "cost": 0.15}]


def test_battery_energy_costs_what_the_night_charge_cost():
    history = _history(
        (2, {"import": 2.0, "battery_charge": 2.0}, {"house": 0.0}),
        (10, {"battery_discharge": 2.0}, {"house": 2.0}),
    )
    found = _costs(history, {"sensor.washer": {_utc(10): 2.0}})
    assert found["devices"][0]["cost"] == pytest.approx(0.20)


def test_a_device_measured_inside_another_counts_once():
    history = _history((10, {"import": 2.0}, {"house": 2.0}))
    found = _costs(
        history,
        {"sensor.circuit": {_utc(10): 1.0}, "sensor.oven": {_utc(10): 0.75}},
        {"sensor.oven": "sensor.circuit"},
    )
    assert sum(d["kwh"] for d in found["devices"]) == pytest.approx(1.0)


def test_nothing_recorded_in_the_range_gives_nothing():
    history = _history((10, {"import": 2.0}, {"house": 2.0}))
    assert _costs(history, {}, span=Span(date(2031, 4, 1), date(2031, 4, 2))) is None
