"""device_advice.py: what one device did in the last days, and what it could do to cost less.

This reads what `core/device_diary.py` judges: the five-minute statistics for the runs, some
weeks of hours for the habits, and the prices of the same days.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Any

from .const import DEVICE_HABIT_DAYS, DEVICE_RUN_DAYS
from .core.device_book import past_prices, prices_ahead, rates_since
from .core.device_diary import Subject, World, best_saving, runs, runs_shown, tips_of
from .core.devices import Device as Installed
from .device_history import Query, by_hour, energy_steps, levels, top_of_hour
from .optional_devices import present_devices

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

    from .device_commands import Home

_FAHRENHEIT = 1.8


@dataclass(frozen=True)
class Diary:
    subjects: Mapping[str, Subject]
    world: World


def _timed(home: Home) -> set[str]:
    """The kinds of device the integration already times itself."""
    present = present_devices(home.coordinator.entry)
    found = set()
    if Installed.EV_CHARGER in present:
        found.add("charger")
    if Installed.IMMERSION_SWITCH in present:
        found.add("water")
    return found


def _warm_sensor(home: Home, device: str) -> str:
    sensor = home.looks[device].shows.get("temperature", "")
    return sensor if sensor.startswith("sensor.") else ""


async def _temperatures(
    hass: HomeAssistant, sensors: list[str], since: datetime
) -> dict[str, list[tuple[datetime, float]]]:
    """Each temperature in degrees Celsius over the last days."""
    read = await levels(hass, Query(sensors, since, "5minute"))
    found = {}
    for sensor, level in read.items():
        state = hass.states.get(sensor)
        if state is not None and state.attributes.get("unit_of_measurement") == "°F":
            level = [(at, (value - 32) / _FAHRENHEIT) for at, value in level]
        found[sensor] = level
    return found


async def _steps(
    hass: HomeAssistant, home: Home, since: datetime, period: str
) -> dict[str, dict[datetime, float]]:
    from utility_devices_lib.costs import apart  # noqa: PLC0415

    query = Query(home.shown, since, "5minute" if period == "5minute" else "hour")
    return apart(await energy_steps(hass, query), home.inside)


async def diary_of(hass: HomeAssistant, home: Home) -> Diary:
    from homeassistant.util import dt as dt_util  # noqa: PLC0415

    from .device_commands import priced_days  # noqa: PLC0415

    now = dt_util.now()
    recent = top_of_hour(now) - timedelta(days=DEVICE_RUN_DAYS)
    first = now.date() - timedelta(days=DEVICE_HABIT_DAYS)
    rates, days = await priced_days(hass, home, first, now.date())
    steps = await _steps(hass, home, recent, "5minute")
    hours = await _steps(hass, home, dt_util.start_of_local_day(first), "hour")
    warm = await _temperatures(
        hass, [s for d in home.shown if (s := _warm_sensor(home, d))], recent
    )
    history = home.coordinator.energy_history.between(
        now.date() - timedelta(days=DEVICE_RUN_DAYS), now.date()
    )
    world = World(
        rates_since(days, {d: by_hour(found) for d, found in steps.items()}, recent),
        await hass.async_add_executor_job(past_prices, rates, history),
        await hass.async_add_executor_job(prices_ahead, rates, now),
        dt_util.get_default_time_zone(),
        dt_util.utcnow(),
        _timed(home),
    )
    subjects = {
        device: Subject(
            look.kind,
            look.awake,
            steps.get(device, {}),
            hours.get(device, {}),
            warm.get(_warm_sensor(home, device), []),
        )
        for device, look in home.looks.items()
    }
    return Diary(subjects, world)


def _today(
    level: list[tuple[datetime, float]], subject: Subject, world: World
) -> dict[str, Any] | None:
    """Today's temperature and when the device ran, for a chart."""
    from utility_devices_lib.runs import spans_of  # noqa: PLC0415

    begin = world.now.astimezone(world.zone).replace(hour=0, minute=0, second=0, microsecond=0)
    today = [(at, value) for at, value in level if at >= begin]
    if len(today) < 2:  # noqa: PLR2004
        return None
    steps = {at: kwh for at, kwh in subject.steps.items() if at >= begin}
    return {
        "start": begin.isoformat(),
        "read": [[at.isoformat(), round(value, 1)] for at, value in today],
        "ran": [
            [start.isoformat(), end.isoformat()]
            for start, end in spans_of(steps, world.now, finished=False)
        ],
    }


async def more_of(hass: HomeAssistant, home: Home, device: str) -> dict[str, Any]:
    """The last runs of a device, its temperature today and its advice."""
    if device not in home.looks:
        return {"runs": [], "warm": None, "tips": []}
    diary = await diary_of(hass, home)
    look, subject = home.looks[device], diary.subjects[device]
    warm = _warm_sensor(home, device)
    cars = {car.id: car.name for car in look.cars}
    since = diary.world.now - timedelta(days=DEVICE_RUN_DAYS)
    read = await levels(hass, Query(list(cars), since, "5minute"))
    read[warm] = list(subject.warm)  # already in degrees Celsius
    return {
        "runs": runs_shown(runs(subject, diary.world), cars, read, warm),
        "warm": _today(read[warm], subject, diary.world),
        "tips": [tip.as_dict() for tip in tips_of(subject, diary.world)],
    }


async def ways_of(hass: HomeAssistant, home: Home) -> list[dict[str, Any]]:
    """The one biggest saving of each device over the last days, the biggest first."""
    if not home.looks:
        return []
    diary = await diary_of(hass, home)
    names = {device.id: device.name for device in home.devices}
    rows = [
        {"id": device, "name": names[device], "icon": home.looks[device].as_dict()["icon"],
         **tip.as_dict()}
        for device, subject in diary.subjects.items()
        if (tip := best_saving(tips_of(subject, diary.world))) is not None
    ]
    return sorted(rows, key=lambda way: -way["saving"])
