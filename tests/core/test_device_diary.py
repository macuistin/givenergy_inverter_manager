"""What is said about a device, and the last times it ran."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from utility_devices_lib.advice import Price, Tip

from custom_components.givenergy_inverter_manager.core.device_diary import (
    Subject,
    World,
    best_saving,
    runs,
    runs_shown,
    tips_of,
)

NOW = datetime(2031, 3, 20, 12, tzinfo=timezone.utc)
START = datetime(2031, 3, 10, tzinfo=timezone.utc)
FIVE = timedelta(minutes=5)
HALF = timedelta(minutes=30)
DAYS = 10


def _price(at: datetime) -> float:
    """Cheap from midnight to 08:00, dear for the rest of the day."""
    return 0.10 if at.hour < 8 else 0.40


def _prices(first: datetime, days: int) -> dict[datetime, Price]:
    moments = (first + HALF * n for n in range(days * 48))
    return {at: Price(_price(at), _price(at), at.hour < 8) for at in moments}


def _steps(hour: int, minutes: int, kwh: float = 0.1) -> dict[datetime, float]:
    """A run of *minutes* from *hour* on each day, with the rest between read as nothing."""
    steps = {START + FIVE * n: 0.0 for n in range(DAYS * 288)}
    for day in range(DAYS):
        at = START + timedelta(days=day, hours=hour)
        for n in range(minutes // 5):
            steps[at + FIVE * n] = kwh
    return steps


def _world(*timed: str) -> World:
    rates = {START + timedelta(hours=n): _price(START + timedelta(hours=n)) for n in range(264)}
    return World(
        rates,
        _prices(START, DAYS),
        _prices(NOW.replace(hour=0), 2),
        timezone.utc,
        NOW,
        timed,
    )


def _subject(kind: str, steps, warm=()) -> Subject:
    hours: dict[datetime, float] = {}
    for at, kwh in steps.items():
        hour = at.replace(minute=0)
        hours[hour] = hours.get(hour, 0.0) + kwh
    return Subject(kind, ("06:00", "23:00"), steps, hours, warm)


def _kinds(tips: list[Tip]) -> list[str]:
    return [tip.kind for tip in tips]


def test_runs_at_a_dear_time_are_told_to_start_at_a_cheap_one():
    tips = tips_of(_subject("washer", _steps(18, 90)), _world())
    assert _kinds(tips)[0] in ("other_time", "cheapest_hours")
    assert tips[0].saving > 0
    assert "steady" not in _kinds(tips)
    assert best_saving(tips) == tips[0]


def test_a_kind_the_integration_times_is_not_told_to_run_at_another_time():
    tips = tips_of(_subject("charger", _steps(18, 90)), _world("charger"))
    assert not {"other_time", "cheapest_hours"} & set(_kinds(tips))
    assert best_saving([Tip("steady")]) is None


def test_heating_that_starts_and_stops_all_day_is_named():
    since = NOW - timedelta(days=2)
    steps = {since + FIVE * n: 0.0 if n % 6 else 0.02 for n in range(2 * 288)}
    assert "short_runs" in _kinds(tips_of(_subject("heat", steps), _world()))


def test_a_tank_that_cools_fast_at_night_is_named():
    warm = [
        (START + timedelta(days=day, minutes=30 * n), 60.0 - n)
        for day in range(DAYS)
        for n in range(12)
    ]
    tips = tips_of(_subject("water", _steps(14, 60), warm), _world("water"))
    assert "tank_cools" in _kinds(tips)


def test_the_last_runs_carry_the_car_that_charged():
    found = runs(_subject("charger", _steps(2, 60, 0.5)), _world())
    level = [
        (START + timedelta(days=day, hours=hour, minutes=minute), value)
        for day in range(DAYS)
        for hour, minute, value in ((1, 55, 30.0), (2, 30, 50.0), (3, 0, 70.0))
    ]
    shown = runs_shown(found, {"sensor.car": "Blue"}, {"sensor.car": level}, "")
    assert len(shown) == 5
    assert shown[0]["start"] > shown[-1]["start"]
    assert (shown[0]["car"], shown[0]["from"], shown[0]["to"]) == ("Blue", 30, 70)
    unknown = runs_shown(found, {"sensor.car": "Blue"}, {}, "")
    assert unknown[0]["car"] is None and "from" not in unknown[0]


def test_the_last_runs_of_a_heater_carry_the_temperature():
    found = runs(_subject("water", _steps(2, 60)), _world())
    level = [(START + timedelta(days=9, hours=h, minutes=55), 40.0 + 10 * h) for h in (1, 2)]
    shown = runs_shown(found, {}, {"sensor.tank": level}, "sensor.tank")
    assert (shown[0]["from"], shown[0]["to"]) == (50, 60)
    assert "car" not in shown[0]
