"""The day after tomorrow's solar lowers tonight's target only by charge that would still be there.

On a dull day in a shoulder month the plan asked for 100% and the day after's forecast, 25.1 kWh
on a 19 kWh battery, took 16 points off it. The house then ran the battery flat by the evening
and bought the difference at the day rate, while the battery had the same room for the day
after's solar either way. The forecast was also the provider's raw figure, although the plan
scaled tomorrow's by its recent accuracy.

These tests pin the two limits in core/day_after.py through the charge target itself.
"""

from __future__ import annotations

from datetime import datetime

import pytest

from custom_components.givenergy_inverter_manager.core.day_after import (
    CarryOver,
    corrected_day_after_kwh,
    day_after_reduction_pct,
    overflow_reduction_pct,
)
from tests.core.flat_rules import calculate_overnight_charge_target

CAPACITY_KWH = 19.0
STRONG_DAY_AFTER_KWH = 25.1
# int(((25.1 / 19.0 x 100) - 100) / 2): the points the forecast alone would take off.
OVERFLOW_PCT = 16
SHOULDER_NIGHT = datetime(2031, 11, 30, 22, 0)


def _decision(**overrides):
    inputs = {
        "current_soc": 10.0,
        "battery_capacity_kwh": CAPACITY_KWH,
        "forecast_kwh": 0.5,
        "inverter_max_kw": 5.0,
        "car_plugged_in": False,
        "min_soc": 4,
        "skip_charge_threshold": 75,
        "average_daily_consumption_kwh": 20.0,
        "cheapest_rate": 0.1,
        "dt": SHOULDER_NIGHT,
    }
    inputs.update(overrides)
    return calculate_overnight_charge_target(**inputs)


class TestOverflow:
    def test_half_the_excess_over_the_capacity_comes_off(self):
        assert overflow_reduction_pct(STRONG_DAY_AFTER_KWH, CAPACITY_KWH) == OVERFLOW_PCT

    @pytest.mark.parametrize("forecast_kwh", [None, 0.0, 8.0, CAPACITY_KWH])
    def test_a_forecast_the_battery_can_hold_takes_nothing_off(self, forecast_kwh):
        assert overflow_reduction_pct(forecast_kwh, CAPACITY_KWH) == 0

    def test_a_battery_with_no_capacity_takes_nothing_off(self):
        assert overflow_reduction_pct(STRONG_DAY_AFTER_KWH, 0.0) == 0


class TestAccuracyFactor:
    def test_the_forecast_is_scaled_by_the_factor(self):
        assert corrected_day_after_kwh(20.0, 0.5) == pytest.approx(10.0)

    def test_no_factor_leaves_the_forecast_as_it_is(self):
        assert corrected_day_after_kwh(20.0, None) == 20.0

    def test_no_forecast_stays_none(self):
        assert corrected_day_after_kwh(None, 0.5) is None


class TestCarryOverLimit:
    def test_a_day_that_ends_on_the_floor_carries_nothing(self):
        assert CarryOver(end_soc_pct=4.0, floor_pct=4.0).spare_pct == 0

    def test_a_battery_below_the_floor_carries_nothing(self):
        assert CarryOver(end_soc_pct=2.0, floor_pct=4.0).spare_pct == 0

    def test_the_reduction_is_never_more_than_the_charge_carried_over(self):
        carry_over = CarryOver(end_soc_pct=10.0, floor_pct=4.0)

        assert day_after_reduction_pct(STRONG_DAY_AFTER_KWH, CAPACITY_KWH, carry_over) == 6

    def test_a_large_carry_over_leaves_the_whole_reduction(self):
        carry_over = CarryOver(end_soc_pct=80.0, floor_pct=4.0)

        reduction = day_after_reduction_pct(STRONG_DAY_AFTER_KWH, CAPACITY_KWH, carry_over)

        assert reduction == OVERFLOW_PCT


class TestTheChargeTarget:
    def test_a_dull_day_that_empties_the_battery_keeps_its_full_target(self):
        """The night this was found on: the plan says 100% and the day after takes nothing off."""
        plain = _decision()
        strong_day_after = _decision(forecast_kwh_d2=STRONG_DAY_AFTER_KWH)

        assert plain.target_soc == 100
        assert strong_day_after.target_soc == 100
        assert "Overmorrow" not in strong_day_after.reason

    def test_a_day_that_ends_just_above_the_minimum_gives_up_only_that(self):
        """18 kWh of load from a full 19 kWh battery leaves 5%, one point above the 4% minimum."""
        decision = _decision(
            average_daily_consumption_kwh=18.0,
            forecast_kwh=0.0,
            forecast_kwh_d2=STRONG_DAY_AFTER_KWH,
        )

        assert decision.target_soc == 99
        assert "reduced target by 1%" in decision.reason

    def test_a_sunny_tomorrow_still_leaves_room_for_the_day_after(self):
        """Tomorrow's solar refills the battery, so the charge carried over is worth giving up."""
        sunny = {"forecast_kwh": 30.0, "average_daily_consumption_kwh": 8.0}
        plain = _decision(**sunny)
        strong_day_after = _decision(**sunny, forecast_kwh_d2=STRONG_DAY_AFTER_KWH)

        assert strong_day_after.target_soc < plain.target_soc
        assert f"reduced target by {OVERFLOW_PCT}%" in strong_day_after.reason

    def test_the_day_after_is_scaled_by_the_accuracy_factor_like_tomorrow(self):
        """25.1 kWh at a factor of 0.59 is 14.8 kWh, which a 19 kWh battery holds."""
        sunny = {"forecast_kwh": 50.0, "average_daily_consumption_kwh": 8.0}
        trusted = _decision(**sunny, forecast_kwh_d2=STRONG_DAY_AFTER_KWH)
        reads_high = _decision(
            **sunny, forecast_kwh_d2=STRONG_DAY_AFTER_KWH, forecast_correction=0.59
        )

        assert "Overmorrow" in trusted.reason
        assert "Overmorrow" not in reads_high.reason

    def test_the_reason_names_the_scaled_forecast(self):
        sunny = {"forecast_kwh": 50.0, "average_daily_consumption_kwh": 8.0}

        decision = _decision(**sunny, forecast_kwh_d2=40.0, forecast_correction=0.8)

        assert "Overmorrow 32.0kWh" in decision.reason
