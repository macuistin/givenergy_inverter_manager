"""device_history.py: what Home Assistant's statistics say each device did."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import TYPE_CHECKING, Any, Literal

from .const import DEVICE_MAX_KWH_PER_HOUR

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

type Period = Literal["5minute", "hour", "day"]


@dataclass(frozen=True)
class Query:
    """Which sensors to read, from when and in what steps."""

    sensors: Sequence[str]
    since: datetime
    period: Period


async def _rows(
    hass: HomeAssistant, query: Query, units: dict[str, str] | None, types: set[str]
) -> dict[str, list[Any]]:
    from homeassistant.components.recorder.statistics import (  # noqa: PLC0415
        statistics_during_period,
    )
    from homeassistant.helpers.recorder import get_instance  # noqa: PLC0415

    if not query.sensors or "recorder" not in hass.config.components:
        return {}
    return await get_instance(hass).async_add_executor_job(
        statistics_during_period,
        hass,
        query.since,
        None,
        set(query.sensors),
        query.period,
        units,
        types,
    )


def _moment(row: Any) -> datetime:
    return datetime.fromtimestamp(row["start"], timezone.utc)


async def energy_steps(hass: HomeAssistant, query: Query) -> dict[str, dict[datetime, float]]:
    """The kWh of each sensor in each step. A reset or a jump is left out."""
    found: dict[str, dict[datetime, float]] = {}
    for sensor, rows in (await _rows(hass, query, {"energy": "kWh"}, {"change"})).items():
        steps = found.setdefault(sensor, {})
        for row in rows:
            kwh = row.get("change")
            if kwh is not None and 0 <= kwh <= DEVICE_MAX_KWH_PER_HOUR:
                steps[_moment(row)] = float(kwh)
    return found


async def levels(hass: HomeAssistant, query: Query) -> dict[str, list[tuple[datetime, float]]]:
    """The average of each battery level or temperature in each step."""
    return {
        sensor: [
            (_moment(row), float(row["mean"])) for row in rows if row.get("mean") is not None
        ]
        for sensor, rows in (await _rows(hass, query, None, {"mean"})).items()
    }


def top_of_hour(moment: datetime) -> datetime:
    return moment.astimezone(timezone.utc).replace(minute=0, second=0, microsecond=0)


def by_hour(steps: dict[datetime, float]) -> dict[datetime, float]:
    hours: dict[datetime, float] = {}
    for moment, kwh in steps.items():
        hour = top_of_hour(moment)
        hours[hour] = hours.get(hour, 0.0) + kwh
    return hours
