"""device_book.py: what each device cost, from the half-hourly history and the saved rates.

The sharing of each hour between solar, battery and grid is `utility_devices_lib`. This module
gives it the price of each half hour under the rates in force that day, and turns what comes back
into the figures the card shows. It reads no clock and writes nothing.

The standing charge and what selling earned belong to no device.
"""

from __future__ import annotations

from bisect import bisect_right
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from typing import Any

from utility_devices_lib.costs import (
    SOLAR,
    SOURCES,
    DayPrices,
    HomeDay,
    Hours,
    Kit,
    Tally,
    apart,
    home_day,
    pool_of,
    split,
    to_cents,
)
from utility_tariffs_lib.tariff import SlotDay, price_curve

from ..const import CONF_BILL_START_DAY
from .shadow_pricing import config_definition
from .tariff import tariff_in_force

# GivEnergy meters the whole home, the battery and what goes into it.
_KIT = Kit(house=True, battery=True, charge_meter=True)


@dataclass(frozen=True)
class Rates:
    """The saved tariff options, and the home's time zone."""

    cfg: Mapping[str, Any]
    timezone_name: str


@dataclass(frozen=True)
class Span:
    """The first and last day asked for."""

    first: date
    last: date


@dataclass(frozen=True)
class Battery:
    """The usable kWh of the battery, or None when it is not known."""

    capacity: float | None


def day_prices(rates: Rates, day: SlotDay) -> DayPrices:
    """The all-in import price of each half hour of *day*."""
    in_force = tariff_in_force(dict(rates.cfg), day.day)
    # The price of a kWh does not depend on the billing day, and a late one has no definition.
    definition = config_definition({**in_force, CONF_BILL_START_DAY: 1}, rates.timezone_name)
    begin = day.start.astimezone(timezone.utc)
    length = timedelta(seconds=day.slot_seconds)
    curve = price_curve(definition, begin, begin + length * day.slot_count)
    starts = [slot.start for slot in curve]
    paid = [
        float(curve[bisect_right(starts, begin + length * index) - 1].import_price)
        for index in range(day.slot_count)
    ]
    return DayPrices(paid, paid)


def home_days(history: Sequence[SlotDay], rates: Rates, battery: Battery) -> list[HomeDay]:
    """The hours of each day, with what the home's energy cost. Give the days oldest first, so
    the cost of what is in the battery carries over from one day to the next."""
    pool = pool_of(history, battery.capacity)
    found = (home_day(day, day_prices(rates, day), _KIT, pool) for day in history)
    return [day for day in found if day is not None]


def device_costs(
    days: Sequence[HomeDay],
    span: Span,
    hours: Mapping[str, Hours],
    inside: Mapping[str, str],
) -> dict[str, Any] | None:
    """What each device cost over *span*, or None when nothing was recorded in it.

    *hours* holds the kWh of each device in each hour, and *inside* the device each one is
    measured inside, so its energy counts once. The money is rounded so the list adds up.
    """
    asked = [day for day in days if span.first <= day.day <= span.last]
    if not asked:
        return None
    named = (
        ((day.day.isoformat(), (day.day - span.first).days), cell)
        for day in asked
        for cell in day.cells
    )
    found = split(named, apart(hours, inside), _KIT)
    costs = {name: round(tally.use.total_cost, 2) for name, tally in found.devices.items()}
    total = round(found.home.total_cost, 2)
    return {
        "first": span.first.isoformat(),
        "last": span.last.isoformat(),
        "days": len(asked),
        "cost": total,
        "kwh": round(found.home.total_kwh, 3),
        "unpriced": round(found.home.unpriced, 3),
        "devices": [
            {"id": name, **_figures(tally, costs[name])} for name, tally in found.devices.items()
        ],
        "rest": _figures(found.rest, round(total - sum(costs.values()), 2)),
    }


def _figures(tally: Tally, cost: float) -> dict[str, Any]:
    use = tally.use
    paid = {name: use.cost[name] for name in SOURCES if name != SOLAR and use.kwh[name] > 0}
    cents = to_cents(paid, cost)
    return {
        "kwh": round(use.total_kwh, 3),
        "cost": cost,
        "sources": [
            {"from": name, "kwh": round(use.kwh[name], 3), "cost": cents.get(name, 0.0)}
            for name in SOURCES
            if use.kwh[name] > 0
        ],
    }


def day_of(moment: str) -> date:
    """The local day of an ISO date or date and time."""
    return datetime.fromisoformat(moment).date()
