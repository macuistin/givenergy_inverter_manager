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
from datetime import date, datetime, time, timedelta, timezone
from typing import Any

from utility_devices_lib.advice import HALF_HOUR, Price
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
from utility_devices_lib.runs import hour_rates
from utility_tariffs_lib.tariff import SlotDay, price_curve
from utility_tariffs_lib.tariff.defaults import SLOT_SECONDS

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
    paid, _sold = _slot_prices(rates, day)
    return DayPrices(paid, paid)


def _slot_prices(rates: Rates, day: SlotDay) -> tuple[list[float], list[float]]:
    """What a kWh cost to buy and paid when sold, in each slot of *day*."""
    begin = day.start.astimezone(timezone.utc)
    length = timedelta(seconds=day.slot_seconds)
    curve = curve_of(rates, day.day, begin, begin + length * day.slot_count)
    starts = [slot.start for slot in curve]
    found = [
        curve[bisect_right(starts, begin + length * index) - 1] for index in range(day.slot_count)
    ]
    return [float(s.import_price) for s in found], [float(s.export_price) for s in found]


def past_prices(rates: Rates, history: Sequence[SlotDay]) -> dict[datetime, Price]:
    """Each half hour of the days: its price, what selling paid and how much was sold."""
    found: dict[datetime, Price] = {}
    for held in history:
        day = held.by_slots_of(SLOT_SECONDS)
        paid, sold = _slot_prices(rates, day)
        begin = day.start.astimezone(timezone.utc)
        for index, spare in enumerate(day.flows["export"]):
            found[begin + HALF_HOUR * index] = Price(paid[index], sold[index], spare)
    return found


def prices_ahead(rates: Rates, now: datetime) -> dict[datetime, Price]:
    """The prices from the start of today to the end of tomorrow."""
    found: dict[datetime, Price] = {}
    for offset in range(2):
        day = now.date() + timedelta(days=offset)
        begin = datetime.combine(day, time(), now.tzinfo).astimezone(timezone.utc)
        end = datetime.combine(day + timedelta(days=1), time(), now.tzinfo)
        curve = curve_of(rates, day, begin, end.astimezone(timezone.utc))
        starts = [slot.start for slot in curve]
        at = begin
        while at < end:
            found[at] = Price(float(curve[bisect_right(starts, at) - 1].import_price))
            at += HALF_HOUR
    return found


def curve_of(rates: Rates, day: date, begin: datetime, end: datetime) -> list[Any]:
    """The price slots of *day*'s rates between *begin* and *end*."""
    in_force = tariff_in_force(dict(rates.cfg), day)
    # The price of a kWh does not depend on the billing day, and a late one has no definition.
    definition = config_definition({**in_force, CONF_BILL_START_DAY: 1}, rates.timezone_name)
    return list(price_curve(definition, begin, end))


def home_days(history: Sequence[SlotDay], rates: Rates, battery: Battery) -> list[HomeDay]:
    """The hours of each day, with what the home's energy cost. Give the days oldest first, so
    the cost of what is in the battery carries over from one day to the next."""
    pool = pool_of(history, battery.capacity)
    found = (home_day(day, day_prices(rates, day), _KIT, pool) for day in history)
    return [day for day in found if day is not None]


def rates_since(
    days: Sequence[HomeDay], hours: Mapping[str, Hours], since: datetime
) -> dict[datetime, float]:
    """What a kWh cost any device in each hour from *since*: the home's own mix."""
    cells = [cell for day in days for cell in day.cells if cell.hour >= since]
    return hour_rates(cells, hours, _KIT)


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
    hourly = span.first == span.last
    named = (
        (
            (str(cell.local_hour), cell.local_hour)
            if hourly
            else (day.day.isoformat(), (day.day - span.first).days),
            cell,
        )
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
        "without": round(found.home.without, 2),
        "unpriced": round(found.home.unpriced, 3),
        "devices": [
            {"id": name, **_figures(tally, costs[name], len(asked))}
            for name, tally in found.devices.items()
        ],
        "rest": _figures(found.rest, round(total - sum(costs.values()), 2), len(asked)),
        "slots": 24 if hourly else (span.last - span.first).days + 1,
        "bars": [
            {
                "name": bar.name,
                "at": bar.at,
                "cost": round(bar.home.total_cost, 4),
                "devices": {name: round(cost, 4) for name, cost in bar.devices.items()},
            }
            for bar in found.bars
        ],
    }


def _figures(tally: Tally, cost: float, days: int) -> dict[str, Any]:
    use = tally.use
    paid = {name: use.cost[name] for name in SOURCES if name != SOLAR and use.kwh[name] > 0}
    cents = to_cents(paid, cost)
    return {
        "kwh": round(use.total_kwh, 3),
        "cost": cost,
        "without": round(use.without, 2),
        "sources": [
            {"from": name, "kwh": round(use.kwh[name], 3), "cost": cents.get(name, 0.0)}
            for name in SOURCES
            if use.kwh[name] > 0
        ],
        "hours": [round(kwh / max(days, 1), 4) for kwh in tally.hours],
    }


def day_of(moment: str) -> date:
    """The local day of an ISO date or date and time."""
    return datetime.fromisoformat(moment).date()
