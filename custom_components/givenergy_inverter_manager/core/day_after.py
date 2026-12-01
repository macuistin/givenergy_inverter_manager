"""
day_after.py: how far the day after tomorrow's solar lowers tonight's charge target.

When the day after's forecast is more than the battery can hold, some of that solar would
overflow. Leaving room for it means carrying less charge into that day. The reduction is half
the forecast's excess over the battery's capacity, in SoC points.

Two limits keep it honest:

  1. The forecast is scaled by the same recent accuracy factor as tomorrow's forecast, so a
     provider that has been reading high does not empty the battery on a figure the plan would
     not trust for tomorrow.
  2. The reduction is never more than the charge the simulated day carries over at its end.
     Only that charge is still in the battery when the day after's solar arrives. Charge the
     house uses up tomorrow leaves no less room, and taking it off tonight's target only moves
     that load to the grid at tomorrow's rate.

Pure Python, no Home Assistant imports.
"""

from __future__ import annotations

from dataclasses import dataclass


def corrected_day_after_kwh(forecast_kwh: float | None, correction: float | None) -> float | None:
    """The day after's forecast scaled by the recent accuracy factor, when there is one."""
    if forecast_kwh is None or correction is None:
        return forecast_kwh
    return forecast_kwh * correction


def overflow_reduction_pct(forecast_kwh: float | None, battery_capacity_kwh: float) -> int:
    """Half the SoC points by which the day after's forecast is more than the battery holds."""
    if forecast_kwh is None or battery_capacity_kwh <= 0:
        return 0
    fill_pct = forecast_kwh / battery_capacity_kwh * 100
    return max(0, int((fill_pct - 100) / 2))


@dataclass(frozen=True)
class CarryOver:
    """The battery at the end of the simulated day, and the level it cannot go below."""

    end_soc_pct: float
    floor_pct: float

    @property
    def spare_pct(self) -> int:
        """Whole SoC points still above the floor when the day ends."""
        return max(0, int(self.end_soc_pct - self.floor_pct))


def day_after_reduction_pct(
    forecast_kwh: float | None, battery_capacity_kwh: float, carry_over: CarryOver
) -> int:
    """The points to take off tonight's target: the overflow, never more than is carried over."""
    reduction_pct = overflow_reduction_pct(forecast_kwh, battery_capacity_kwh)
    return max(0, min(reduction_pct, carry_over.spare_pct))
