"""device_diary.py: what to say about each device, and the last times it ran.

The advice itself is `utility_devices_lib`. This module gathers what it reads and leaves out what
the integration already does: it times the car charger and the immersion itself, so neither is
told to run at another time. Readings are passed in, so it reads no clock and writes nothing.
"""

from __future__ import annotations

from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import datetime, timedelta, tzinfo
from typing import Any

from utility_devices_lib.advice import (
    Habit,
    Price,
    Tip,
    advice,
    next_start,
    short_runs,
    tank_cools,
)
from utility_devices_lib.cars import ends_of, who
from utility_devices_lib.runs import Run, runs_of, spans_of
from utility_devices_lib.types import KINDS, WATER

_TIMED = ("other_time", "cheapest_hours")
MAX_RUNS = 5
_HOUR = timedelta(hours=1)

type Hours = Mapping[datetime, float]
type Level = Sequence[tuple[datetime, float]]


@dataclass(frozen=True)
class Subject:
    """One device: its kind, when people are up for it, and what it did."""

    kind: str
    awake: tuple[str, str]
    steps: Hours  # kWh in each five minutes of the last days
    hours: Hours  # kWh in each hour of the last weeks
    warm: Level = ()  # a tank's temperature, in degrees Celsius


@dataclass(frozen=True)
class World:
    """What every device is judged against."""

    rates: Mapping[datetime, float]  # what a kWh cost any device, by the hour
    prices: Mapping[datetime, Price]  # each past half hour
    ahead: Mapping[datetime, Price]  # today and tomorrow
    zone: tzinfo
    now: datetime
    timed: Collection[str] = ()  # the kinds the integration already times


def runs(subject: Subject, world: World) -> list[Run]:
    return runs_of(subject.steps, world.rates, world.now)


def tips_of(subject: Subject, world: World) -> list[Tip]:
    """What is worth saying about one device, the biggest saving first."""
    up, down = (int(clock[:2]) * 60 + int(clock[3:5]) for clock in subject.awake)
    habit = Habit(
        KINDS[subject.kind],
        runs(subject, world),
        subject.hours,
        world.rates,
        {**world.ahead, **world.prices},
        world.zone,
        world.now,
        (up, down),
    )
    found = advice(habit)
    if subject.kind in world.timed:
        found = [tip for tip in found if tip.kind not in _TIMED]
    found = [_with_next(tip, habit, world.ahead) for tip in found]
    if habit.kind.comfort and (short := short_runs(subject.steps, world.now)) is not None:
        found.append(short)
    if subject.kind == WATER and subject.warm:
        spans = spans_of(subject.steps, world.now)
        if (cools := tank_cools(subject.warm, spans, world.zone)) is not None:
            found.append(cools)
    # "Nothing to change" beside something to change would read as a mistake.
    if len(found) > 1:
        found = [tip for tip in found if tip.kind not in ("steady", "cheap_already")]
    return found


def _with_next(tip: Tip, habit: Habit, ahead: Mapping[datetime, Price]) -> Tip:
    """Say when the next cheap start is, where the cheapest hours move from day to day."""
    if tip.kind != "cheapest_hours" or (start := next_start(habit, ahead)) is None:
        return tip
    return replace(tip, detail={**tip.detail, "next": start.isoformat()})


def best_saving(tips: Sequence[Tip]) -> Tip | None:
    worth = [tip for tip in tips if tip.saving]
    return max(worth, key=lambda tip: tip.saving or 0.0) if worth else None


def runs_shown(
    found: Sequence[Run], cars: Mapping[str, str], levels: Mapping[str, Level], warm: str
) -> list[dict[str, Any]]:
    """The last runs, the latest first, each with the car or the temperature it moved."""
    return [_shown(run, cars, levels, warm) for run in reversed(found[-MAX_RUNS:])]


def _shown(
    run: Run, cars: Mapping[str, str], levels: Mapping[str, Level], warm: str
) -> dict[str, Any]:
    row: dict[str, Any] = {
        "start": run.start.isoformat(),
        "end": run.end.isoformat(),
        "kwh": round(run.kwh, 3),
        "cost": round(run.cost, 2),
    }
    car = who({n: levels.get(n, []) for n in cars}, run.start - _HOUR, run.end + _HOUR)
    if cars:
        row["car"] = None if car is None else cars[car]
    ends = ends_of(levels.get(car or warm, []), run.start, run.end)
    if ends is not None and ends[1] > ends[0]:
        row["from"], row["to"] = round(ends[0]), round(ends[1])
    return row
