"""
rules.py — All decision logic for GivEnergy Inverter Manager.

Every function here is pure Python with no HA imports — fully unit-testable.

The algorithm parameters this module uses are documented named constants in const.py.
Nothing is hardcoded as a bare magic number.

Sections:
  monthly_solar_fractions()           — latitude-based seasonal solar estimate
  calculate_overnight_charge_target() — what SoC to charge to tonight
  should_divert_to_immersion()        — whether to run the immersion heater
  suggest_appliance_run()             — whether now is a good time for a high-load appliance
  decide_ev_charger_action()          — what mode the EV charger should be in
"""

from __future__ import annotations

import math
import statistics
from collections.abc import Sequence
from dataclasses import dataclass, field, replace
from datetime import date, datetime
from typing import Any

from ..const import (
    APPLIANCE_MIN_BATTERY_SOC,
    APPLIANCE_RATE_THRESHOLD,
    CHARGE_EV_SOC_BONUS,
    CHARGE_FORECAST_CORRECTION_MAX,
    CHARGE_FORECAST_CORRECTION_MIN,
    CHARGE_FORECAST_CORRECTION_MIN_DAYS,
    CHARGE_FORECAST_CORRECTION_MIN_KWH,
    CHARGE_LOAD_PROFILE_MIN_COVERAGE,
    CHARGE_LOAD_PROFILE_MIN_DAYS,
    CHARGE_LOAD_PROFILE_SAME_WEEKDAY_MIN_DAYS,
    CHARGE_MIN_TARGET_HEADROOM_PCT,
    CHARGE_PEAK_SOLAR_HOURS,
    CHARGE_SHOULDER_MIN_SOC,
    CHARGE_SKIP_HEADROOM,
    CHARGE_SOLAR_USABLE_FRACTION,
    CHARGE_STRONG_BUFFER,
    CHARGE_SUMMER_MIN_TARGET_SOC,
    CHARGE_WINTER_SKIP_SOC_PCT,
    CLIPPING_THRESHOLD_PERCENT,
    DEFAULT_CURRENCY_SYMBOL,
    EV_CHARGER_MIN_POWER_W,
    SENSOR_OUTAGE_HOLD_LIMIT_S,
    SURPLUS_DIVERT_MIN_POWER_W,
    SURPLUS_DIVERT_SOC_THRESHOLD,
)
from ..lib.ev import SURPLUS_MODE_DEFAULTS, EVCharger
from ..lib.solar.shape import DEFAULT_SOLAR_END_MINUTE, DEFAULT_SOLAR_SHAPE, valid_shape
from .battery import (
    NightClock,
    NightEstimateInputs,
    estimate_will_survive_night,
    hours_until_solar,
    minute_of_day,
    paused_night,
)
from .battery_pause import PauseWindow, with_note
from .day_after import CarryOver, corrected_day_after_kwh, day_after_reduction_pct
from .immersion_ready import ReadyPlan
from .seasons import NORTHERN_SEASONS, SeasonRules

# ── Seasonal solar fractions ──────────────────────────────────────────────────


def monthly_solar_fractions(latitude_deg: float) -> dict[int, float]:
    """
    Calculate relative monthly solar generation potential from latitude.

    Uses the Liu & Jordan extraterrestrial radiation formula — purely
    astronomical (day length × solar angle), no cloud-cover correction.
    Normalized so the peak month = 1.0.

    Called once at coordinator startup using hass.config.latitude.

    Examples:
      53°N (Ireland)  → Jun ~1.0, Dec ~0.14
      48°N (France)   → Jun ~1.0, Dec ~0.20
      37°N (Spain)    → Jun ~1.0, Dec ~0.41
      51°N (London)   → Jun ~1.0, Dec ~0.12
    """
    lat = math.radians(latitude_deg)
    # Mid-month representative day of year
    mid_doy = [17, 47, 75, 105, 135, 162, 198, 228, 258, 288, 318, 344]

    raw: dict[int, float] = {}
    for month, doy in enumerate(mid_doy, 1):
        decl = math.radians(23.45 * math.sin(math.radians(360 / 365 * (doy - 81))))
        cos_ws = max(-1.0, min(1.0, -math.tan(lat) * math.tan(decl)))
        ws = math.acos(cos_ws)
        h0 = max(
            0.0,
            ws * math.sin(lat) * math.sin(decl) + math.cos(lat) * math.cos(decl) * math.sin(ws),
        )
        raw[month] = h0

    peak = max(raw.values()) or 1.0
    return {m: round(v / peak, 3) for m, v in raw.items()}


# ── Overnight charge decision ─────────────────────────────────────────────────

# Normalized per-slot solar weights, the bell curve the plan assumes with no forecast shape.
_SOLAR_SLOT_WEIGHTS: tuple[float, ...] = DEFAULT_SOLAR_SHAPE

# The clause the reason carries when the plan used the forecast's own shape.
SHAPE_REASON = "Solar follows your forecast's shape."


_PROFILE_DAY_WEIGHTS = (1.0, 0.85, 0.7, 0.6, 0.5, 0.45, 0.4)


def build_load_profile(
    history: Sequence[dict[str, Any]],
    target_weekday: int,
) -> list[float] | None:
    """
    Build a 48-slot baseline load profile (kWh per 30 min) from stored daily records.

    Each record is {"date": ISO date, "slots": 48 kWh values, "coverage": 0-1}, oldest
    first. Records covering less than CHARGE_LOAD_PROFILE_MIN_COVERAGE of the day are
    skipped. Returns None when fewer than CHARGE_LOAD_PROFILE_MIN_DAYS complete days
    remain. When at least CHARGE_LOAD_PROFILE_SAME_WEEKDAY_MIN_DAYS complete days fall
    on target_weekday (Monday=0), only those are used. Newer days weigh more.
    """
    complete: list[tuple[int, list[float]]] = []
    for entry in history:
        try:
            slots = [float(v) for v in entry["slots"]]
            weekday = date.fromisoformat(entry["date"]).weekday()
            coverage = float(entry["coverage"])
        except (KeyError, TypeError, ValueError):
            continue
        if len(slots) == 48 and coverage >= CHARGE_LOAD_PROFILE_MIN_COVERAGE:
            complete.append((weekday, slots))

    if len(complete) < CHARGE_LOAD_PROFILE_MIN_DAYS:
        return None

    same_weekday = [c for c in complete if c[0] == target_weekday]
    chosen = (
        same_weekday
        if len(same_weekday) >= CHARGE_LOAD_PROFILE_SAME_WEEKDAY_MIN_DAYS
        else complete
    )
    newest_first = list(reversed(chosen))[: len(_PROFILE_DAY_WEIGHTS)]
    total_weight = sum(_PROFILE_DAY_WEIGHTS[: len(newest_first)])
    return [
        sum(slots[i] * _PROFILE_DAY_WEIGHTS[n] for n, (_, slots) in enumerate(newest_first))
        / total_weight
        for i in range(48)
    ]


@dataclass(frozen=True)
class ForecastAccuracy:
    """What the accuracy correction has measured and whether it is applied yet.

    measured_factor is the median actual/forecast ratio of the usable days, None with none.
    applied_factor is that median limited to CHARGE_FORECAST_CORRECTION_MIN..MAX, None until
    days_needed usable days exist.
    """

    days_stored: int
    usable_days: int
    days_needed: int
    measured_factor: float | None
    applied_factor: float | None

    @property
    def applied(self) -> bool:
        return self.applied_factor is not None

    @property
    def status(self) -> str:
        """The state of the correction in plain words."""
        if self.applied_factor is None:
            return f"Waiting for data: {self.usable_days} of {self.days_needed} days"
        text = f"Applied: x{self.applied_factor:.2f} from {self.usable_days} usable days"
        if self.measured_factor is not None and round(self.measured_factor, 2) != round(
            self.applied_factor, 2
        ):
            text += (
                f" (measured {self.measured_factor:.2f}, limited to "
                f"{CHARGE_FORECAST_CORRECTION_MIN} to {CHARGE_FORECAST_CORRECTION_MAX})"
            )
        return text


def _usable_ratio(record: dict[str, Any]) -> float | None:
    """actual/forecast of one stored day, None when the day does not count."""
    try:
        forecast = float(record["forecast"])
        actual = float(record["actual"])
        clipped = bool(record.get("clipped", False))
    except (KeyError, TypeError, ValueError):
        return None
    if clipped:
        return None
    if forecast < CHARGE_FORECAST_CORRECTION_MIN_KWH or actual < CHARGE_FORECAST_CORRECTION_MIN_KWH:
        return None
    return actual / forecast


def forecast_accuracy(records: Sequence[dict[str, Any]]) -> ForecastAccuracy:
    """
    Measure the correction from recent {"forecast", "actual", "clipped"} records.

    Days where the forecast or actual is under CHARGE_FORECAST_CORRECTION_MIN_KWH, or
    where the inverter was clipping, are ignored. The factor is applied only with
    CHARGE_FORECAST_CORRECTION_MIN_DAYS usable days.
    """
    ratios = [r for r in map(_usable_ratio, records) if r is not None]
    median = statistics.median(ratios) if ratios else None
    enough = len(ratios) >= CHARGE_FORECAST_CORRECTION_MIN_DAYS
    applied = (
        max(CHARGE_FORECAST_CORRECTION_MIN, min(CHARGE_FORECAST_CORRECTION_MAX, median))
        if enough and median is not None
        else None
    )
    return ForecastAccuracy(
        days_stored=len(records),
        usable_days=len(ratios),
        days_needed=CHARGE_FORECAST_CORRECTION_MIN_DAYS,
        measured_factor=median,
        applied_factor=applied,
    )


def forecast_correction_factor(records: Sequence[dict[str, Any]]) -> float | None:
    """The factor to scale the forecast by, None until enough days are usable."""
    return forecast_accuracy(records).applied_factor


def _profile_usable(load_profile: list[float] | None) -> bool:
    return (
        load_profile is not None
        and len(load_profile) == 48
        and min(load_profile) >= 0
        and sum(load_profile) > 0
    )


def _slot_loads_kwh(avg_daily_kwh: float, load_profile: list[float] | None) -> list[float]:
    """Per-slot load for the simulation: the profile scaled to avg_daily_kwh, else flat."""
    if load_profile is not None and _profile_usable(load_profile):
        scale = avg_daily_kwh / sum(load_profile)
        return [v * scale for v in load_profile]
    return [avg_daily_kwh / 48] * 48


def usable_slot_loads_kwh(
    avg_daily_kwh: float, load_profile: list[float] | None
) -> list[float] | None:
    """The 48 slot loads the charge simulation uses, or None when there is no usable profile."""
    if not _profile_usable(load_profile):
        return None
    return _slot_loads_kwh(avg_daily_kwh, load_profile)


@dataclass(frozen=True)
class _SimulatedDay:
    """One day to simulate: the solar forecast, the battery size and the load per slot."""

    forecast_kwh: float
    battery_capacity_kwh: float
    slot_loads_kwh: list[float]
    solar_weights: tuple[float, ...] = _SOLAR_SLOT_WEIGHTS
    pause: PauseWindow | None = None


def _battery_net_kwh(day: _SimulatedDay, slot: int, net_kwh: float) -> float:
    """The part of a slot's solar surplus or shortfall that reaches the battery.

    A shortfall of solar is met from the battery, except in the paused share of the slot,
    where the grid meets it. A surplus charges the battery whether it is paused or not.
    """
    if net_kwh < 0 and day.pause is not None:
        return net_kwh * (1 - day.pause.paused_fraction(slot))
    return net_kwh


def _slot_net_pct(day: _SimulatedDay, slot: int, weight: float, slot_load_kwh: float) -> float:
    """The battery's change over one slot, in points of its capacity."""
    net_kwh = _battery_net_kwh(day, slot, day.forecast_kwh * weight - slot_load_kwh)
    return net_kwh / day.battery_capacity_kwh * 100


def _simulate_min_soc(start_soc_pct: float, day: _SimulatedDay, from_slot: int = 0) -> float:
    """Simulate one day from start_soc_pct at from_slot. Return the minimum SoC reached."""
    soc_pct = start_soc_pct
    min_reached = start_soc_pct
    slots = enumerate(zip(day.solar_weights, day.slot_loads_kwh, strict=True))
    for slot, (weight, slot_load_kwh) in slots:
        if slot < from_slot:
            continue
        net_pct = _slot_net_pct(day, slot, weight, slot_load_kwh)
        soc_pct = max(0.0, min(100.0, soc_pct + net_pct))
        min_reached = min(min_reached, soc_pct)
    return min_reached


@dataclass(frozen=True)
class _SlotStep:
    """The battery level after one slot, and what the grid gave or took in it."""

    soc_pct: float
    import_kwh: float
    export_kwh: float


def _step_slot(day: _SimulatedDay, slot: int, soc_pct: float, floor_pct: float) -> _SlotStep:
    """One slot of the simulated day, with the battery held between floor_pct and full.

    The paused share of a shortfall and any shortfall below the floor come from the grid.
    Solar the full battery cannot take goes to the grid. A battery that starts below the
    floor does not discharge further.
    """
    net_kwh = day.forecast_kwh * day.solar_weights[slot] - day.slot_loads_kwh[slot]
    battery_kwh = _battery_net_kwh(day, slot, net_kwh)
    to_kwh = day.battery_capacity_kwh / 100
    wanted_pct = soc_pct + battery_kwh / day.battery_capacity_kwh * 100
    lowest_pct = min(soc_pct, floor_pct)
    return _SlotStep(
        soc_pct=max(lowest_pct, min(100.0, wanted_pct)),
        import_kwh=battery_kwh - net_kwh + max(0.0, lowest_pct - wanted_pct) * to_kwh,
        export_kwh=max(0.0, wanted_pct - 100.0) * to_kwh,
    )


@dataclass(frozen=True)
class DayFlows:
    """The simulated day slot by slot: grid import and export per slot, and the battery."""

    import_kwh: tuple[float, ...]
    export_kwh: tuple[float, ...]
    end_soc_pct: float
    min_soc_pct: float


def _simulate_flows(day: _SimulatedDay, start_soc_pct: float, floor_pct: float) -> DayFlows:
    soc_pct = lowest_pct = start_soc_pct
    imports: list[float] = []
    exports: list[float] = []
    for slot in range(len(day.solar_weights)):
        step = _step_slot(day, slot, soc_pct, floor_pct)
        soc_pct = step.soc_pct
        lowest_pct = min(lowest_pct, soc_pct)
        imports.append(step.import_kwh)
        exports.append(step.export_kwh)
    return DayFlows(tuple(imports), tuple(exports), soc_pct, lowest_pct)


def _find_minimum_charge_target(day: _SimulatedDay, min_soc: int) -> int:
    """
    Binary search for the lowest overnight target SoC that keeps the battery
    above min_soc throughout the simulated day.

    More charge → higher min SoC → monotonically safe to binary search.
    """
    lo, hi = min_soc, 100
    while lo < hi:
        mid = (lo + hi) // 2
        if _simulate_min_soc(mid, day) >= min_soc:
            hi = mid
        else:
            lo = mid + 1
    return lo


def _blend_forecast_p10(
    forecast_kwh: float,
    forecast_kwh_p10: float | None,
    conservatism: float,
) -> tuple[float, str]:
    """Return (blended_forecast_kwh, blend_suffix_for_reason_string)."""
    if forecast_kwh_p10 is None or conservatism <= 0.0:
        return forecast_kwh, ""
    weight = max(0.0, min(1.0, conservatism))
    blended = (1.0 - weight) * forecast_kwh + weight * forecast_kwh_p10
    note = f" (cautious forecast, {weight:.0%} of the way from the typical to the low estimate)"
    return blended, note


@dataclass
class ChargeDecision:
    """Result of the overnight charge calculation."""

    target_soc: int
    skip_charge: bool
    reason: str
    forecast_kwh: float
    current_soc: float
    battery_capacity: float
    car_plugged_in: bool
    cost_to_charge: float


@dataclass(frozen=True)
class ChargeInputs:
    """The battery, load and tariff figures tonight's charge target is worked out from."""

    current_soc: float
    battery_capacity_kwh: float
    min_soc: int
    skip_charge_threshold: int
    car_plugged_in: bool
    inverter_max_kw: float
    average_daily_consumption_kwh: float
    cheapest_rate: float
    load_profile: list[float] | None = None
    solar_power_w: float = 0.0
    seasons: SeasonRules = NORTHERN_SEASONS
    # The minute of the day solar is expected to stop today, which starts the night window in
    # daylight (battery.night_window).
    solar_end_minute: float = DEFAULT_SOLAR_END_MINUTE
    # The window in which the battery does not discharge, None when there is none. The grid
    # serves the house then, so the load of those slots does not run the battery down.
    battery_pause: PauseWindow | None = None


@dataclass(frozen=True)
class SolarForecast:
    """The solar forecasts (p50 and p10) for the day the charge serves and the day after it."""

    forecast_kwh: float | None
    solar_fractions: dict[int, float] | None = None
    forecast_kwh_p10: float | None = None
    forecast_conservatism: float = 0.0
    forecast_kwh_d2: float | None = None
    forecast_correction: float | None = None
    # The forecast's own 48 half-hour weights, when its provider gives them. Used only with a
    # forecast total from the same provider, never with the seasonal estimate.
    solar_shape: tuple[float, ...] | None = None


@dataclass(frozen=True)
class _ResolvedForecast:
    kwh: float
    source: str


@dataclass(frozen=True)
class _Tonight:
    """Everything the non-winter steps need, with the forecast resolved."""

    inputs: ChargeInputs
    min_soc: int
    forecast_kwh: float
    forecast_source: str
    forecast_kwh_d2: float | None
    solar_shape: tuple[float, ...] | None = None


@dataclass(frozen=True)
class _SkipCheck:
    skips: bool
    blocked_note: str = ""
    # The battery pause that falls in the night the check judged, None when none does.
    pause: PauseWindow | None = None


@dataclass(frozen=True)
class _ChargePlan:
    """The decision before the battery figures are copied in from ChargeInputs."""

    target_soc: int
    skip_charge: bool
    reason: str
    forecast_kwh: float
    cost_to_charge: float


def _kwh_to_charge(battery_capacity_kwh: float, current_soc: float, target_soc: int) -> float:
    """The energy from the SoC now up to the target, nothing when the target is not above it."""
    return max(0.0, battery_capacity_kwh * (target_soc - current_soc) / 100)


def _cost_to_charge(inputs: ChargeInputs, target_soc: int) -> float:
    kwh_to_charge = _kwh_to_charge(inputs.battery_capacity_kwh, inputs.current_soc, target_soc)
    return kwh_to_charge * inputs.cheapest_rate


def charge_cost(decision: ChargeDecision, cheapest_rate: float) -> float:
    """What the decision's charge costs at the cheapest rate, zero on a skipped night.

    Priced the same way as the plan, so a decision whose target an override or the cap
    changed costs what will be written.
    """
    if decision.skip_charge:
        return 0.0
    kwh_to_charge = _kwh_to_charge(
        decision.battery_capacity, decision.current_soc, decision.target_soc
    )
    return kwh_to_charge * cheapest_rate


def _build_decision(inputs: ChargeInputs, plan: _ChargePlan) -> ChargeDecision:
    """The only place a ChargeDecision is constructed."""
    return ChargeDecision(
        target_soc=plan.target_soc,
        skip_charge=plan.skip_charge,
        reason=plan.reason,
        forecast_kwh=plan.forecast_kwh,
        current_soc=inputs.current_soc,
        battery_capacity=inputs.battery_capacity_kwh,
        car_plugged_in=inputs.car_plugged_in,
        cost_to_charge=plan.cost_to_charge,
    )


def _no_capacity_plan(inputs: ChargeInputs) -> _ChargePlan:
    """A battery with no capacity has nothing to charge, and the simulation divides by it."""
    return _ChargePlan(
        target_soc=inputs.min_soc,
        skip_charge=True,
        reason="Skip: the battery capacity is not set, so there is nothing to plan.",
        forecast_kwh=0.0,
        cost_to_charge=0.0,
    )


def _winter_plan(inputs: ChargeInputs, month: int) -> _ChargePlan:
    """Solar is negligible in Dec-Feb, so always fill the battery.

    Skips the forecast simulation entirely. That saves a register write and is
    nearly always the correct decision.
    """
    return _ChargePlan(
        target_soc=100,
        skip_charge=inputs.current_soc >= CHARGE_WINTER_SKIP_SOC_PCT,
        reason=f"Winter month ({month}) — charging to 100%.",
        forecast_kwh=0.0,
        cost_to_charge=_cost_to_charge(inputs, 100),
    )


def _seasonal_min_soc(configured_min_soc: int, month: int, seasons: SeasonRules) -> int:
    """Shoulder months raise the floor: heating load varies and the forecast is less reliable.

    A winter month that plans from the forecast uses the same raised floor, in place of the
    fixed 100% target.
    """
    if month in seasons.shoulder_months or (
        seasons.winter_uses_forecast and month in seasons.winter_months
    ):
        return max(configured_min_soc, CHARGE_SHOULDER_MIN_SOC)
    return configured_min_soc


def _seasonal_forecast(
    inputs: ChargeInputs, forecast: SolarForecast, month: int
) -> _ResolvedForecast:
    """Estimate tomorrow's yield from latitude when no forecast integration is configured."""
    fractions = forecast.solar_fractions or {}
    seasonal_fraction = fractions.get(month, 0.5)
    estimated_peak_hours = CHARGE_PEAK_SOLAR_HOURS * seasonal_fraction
    return _ResolvedForecast(
        kwh=inputs.inverter_max_kw * estimated_peak_hours,
        source=f"seasonal estimate (month={month}, lat-derived)",
    )


def _correction_limit_note(correction: float) -> str:
    """Say so when the accuracy factor sits on one of its limits."""
    if correction <= CHARGE_FORECAST_CORRECTION_MIN:
        return " (at the lower limit)"
    if correction >= CHARGE_FORECAST_CORRECTION_MAX:
        return " (at the upper limit)"
    return ""


def _integration_forecast(forecast_kwh: float, correction: float | None) -> _ResolvedForecast:
    """Use the integration's forecast, scaled by how accurate it has recently been."""
    source = "forecast integration"
    if correction is not None and correction != 1.0:
        forecast_kwh *= correction
        source += f", x{correction:.2f} recent accuracy{_correction_limit_note(correction)}"
    return _ResolvedForecast(kwh=forecast_kwh, source=source)


def _missing_p10_note(forecast: SolarForecast) -> str:
    """Say so when conservatism is set but the integration forecast has no P10 to blend with."""
    if forecast.forecast_kwh is None or forecast.forecast_kwh_p10 is not None:
        return ""
    if forecast.forecast_conservatism <= 0.0:
        return ""
    return ", no low estimate available, so the forecast is used as it is"


def _resolve_forecast(
    inputs: ChargeInputs, forecast: SolarForecast, month: int
) -> _ResolvedForecast:
    if forecast.forecast_kwh is None:
        base = _seasonal_forecast(inputs, forecast, month)
    else:
        base = _integration_forecast(forecast.forecast_kwh, forecast.forecast_correction)
    blended_kwh, blend_suffix = _blend_forecast_p10(
        base.kwh, forecast.forecast_kwh_p10, forecast.forecast_conservatism
    )
    return _ResolvedForecast(
        kwh=blended_kwh, source=base.source + blend_suffix + _missing_p10_note(forecast)
    )


def _is_skip_candidate(tonight: _Tonight) -> bool:
    """High enough battery, no car, and a forecast well above what the battery can absorb."""
    inputs = tonight.inputs
    usable_capacity = inputs.battery_capacity_kwh * (1 - tonight.min_soc / 100)
    expected_solar_fill = min(tonight.forecast_kwh * CHARGE_SOLAR_USABLE_FRACTION, usable_capacity)
    return (
        inputs.current_soc >= inputs.skip_charge_threshold
        and not inputs.car_plugged_in
        and tonight.forecast_kwh > expected_solar_fill * CHARGE_SKIP_HEADROOM
    )


def _day_holds_without_charge(tonight: _Tonight, soc_at_sunrise: float) -> bool:
    """True when the simulated day never takes the battery below the minimum SoC with no charge.

    The configured minimum is the floor here, not the raised seasonal one, which is a margin
    for planning a charge and not a level the battery must hold on a night with none.

    It runs the same day the charge target is searched over, from the first slot with solar
    and the level the battery will have then. The hours before it are already in that level,
    so counting them again would charge the night's load twice.
    """
    day = _day_to_simulate(tonight.inputs, tonight.forecast_kwh, tonight.solar_shape)
    first_solar = next((i for i, w in enumerate(day.solar_weights) if w > 0), 0)
    return _simulate_min_soc(soc_at_sunrise, day, first_solar) >= tonight.inputs.min_soc


def _try_skip(tonight: _Tonight, dt: datetime) -> _SkipCheck:
    """Skip only if the battery lasts until solar starts and the simulated day then holds."""
    if not _is_skip_candidate(tonight):
        return _SkipCheck(skips=False)
    inputs = tonight.inputs
    clock = NightClock(minute_of_day(dt), inputs.solar_power_w, inputs.solar_end_minute)
    paused = paused_night(inputs.battery_pause, clock)
    survives, soc_at_sunrise, survival_note = estimate_will_survive_night(
        NightEstimateInputs(
            current_soc=inputs.current_soc,
            battery_capacity_kwh=inputs.battery_capacity_kwh,
            min_soc=float(inputs.min_soc),
            hours_until_solar=hours_until_solar(clock),
            average_hourly_consumption_kwh=inputs.average_daily_consumption_kwh / 24,
            paused=paused,
        )
    )
    pause = paused.window if paused else None
    if not survives:
        return _SkipCheck(skips=False, blocked_note=f" Not skipping: {survival_note}", pause=pause)
    if not _day_holds_without_charge(tonight, soc_at_sunrise):
        note = (
            f" Not skipping: with no charge the battery would be {soc_at_sunrise:.0f}% at "
            "sunrise and the simulated day takes it below the minimum SoC."
        )
        return _SkipCheck(skips=False, blocked_note=note, pause=pause)
    return _SkipCheck(skips=True, pause=pause)


def _skip_plan(tonight: _Tonight, pause: PauseWindow | None = None) -> _ChargePlan:
    return _ChargePlan(
        target_soc=tonight.min_soc + CHARGE_STRONG_BUFFER,
        skip_charge=True,
        reason=with_note(
            f"Battery at {tonight.inputs.current_soc:.0f}%, good solar forecast "
            f"({tonight.forecast_kwh:.1f}kWh from {tonight.forecast_source}). "
            "Skipping overnight charge.",
            pause,
        ),
        forecast_kwh=tonight.forecast_kwh,
        cost_to_charge=0.0,
    )


def _overmorrow_reduction(tonight: _Tonight, day: _SimulatedDay, target_soc: int) -> int:
    """Points off tonight's target for d+2 solar that would overflow (core/day_after.py)."""
    inputs = tonight.inputs
    if tonight.forecast_kwh_d2 is None or inputs.car_plugged_in:
        return 0
    floor_pct = float(inputs.min_soc)
    end_soc_pct = _simulate_flows(day, float(target_soc), floor_pct).end_soc_pct
    carry_over = CarryOver(end_soc_pct, floor_pct)
    return day_after_reduction_pct(tonight.forecast_kwh_d2, inputs.battery_capacity_kwh, carry_over)


def _day_to_simulate(
    inputs: ChargeInputs, forecast_kwh: float, solar_shape: tuple[float, ...] | None
) -> _SimulatedDay:
    """The day the plan simulates: the forecast spread by its shape, and the per-slot load."""
    return _SimulatedDay(
        forecast_kwh,
        inputs.battery_capacity_kwh,
        _slot_loads_kwh(inputs.average_daily_consumption_kwh, inputs.load_profile),
        solar_shape or _SOLAR_SLOT_WEIGHTS,
        inputs.battery_pause,
    )


def _simulated_plan(tonight: _Tonight, skip_blocked_note: str) -> _ChargePlan:
    """Forward SoC simulation (PALM algorithm).

    Binary-searches for the minimum overnight charge that keeps SoC >= min_soc
    throughout the simulated day (48 half-hour slots, bell-curve solar profile).
    """
    inputs = tonight.inputs
    day = _day_to_simulate(inputs, tonight.forecast_kwh, tonight.solar_shape)
    target_soc = _find_minimum_charge_target(day, tonight.min_soc)
    reason = (
        f"Forward simulation: {tonight.forecast_kwh:.1f}kWh forecast "
        f"({tonight.forecast_source}). Target {target_soc}%.{skip_blocked_note}"
    )
    if _profile_usable(inputs.load_profile):
        reason += " Per-slot load profile used."
    if tonight.solar_shape is not None:
        reason += f" {SHAPE_REASON}"
    reason = with_note(reason, inputs.battery_pause)

    reduction = _overmorrow_reduction(tonight, day, target_soc)
    if reduction > 0:
        target_soc = max(tonight.min_soc, target_soc - reduction)
        reason += f" Overmorrow {tonight.forecast_kwh_d2:.1f}kWh → reduced target by {reduction}%."

    if inputs.car_plugged_in:
        target_soc = min(100, target_soc + CHARGE_EV_SOC_BONUS)
        reason += " Car plugged in — added buffer."

    floor = tonight.min_soc + CHARGE_MIN_TARGET_HEADROOM_PCT
    if floor > target_soc and floor >= CHARGE_SUMMER_MIN_TARGET_SOC:
        reason += (
            f" Raised to {min(floor, 100)}%, the minimum SoC plus "
            f"{CHARGE_MIN_TARGET_HEADROOM_PCT} points of headroom."
        )
    target_soc = min(max(target_soc, floor), 100)
    if target_soc < CHARGE_SUMMER_MIN_TARGET_SOC:
        target_soc = CHARGE_SUMMER_MIN_TARGET_SOC
        reason += f" Raised to the {CHARGE_SUMMER_MIN_TARGET_SOC}% floor."
    return _ChargePlan(
        target_soc=target_soc,
        skip_charge=False,
        reason=reason,
        forecast_kwh=tonight.forecast_kwh,
        cost_to_charge=_cost_to_charge(inputs, target_soc),
    )


def usable_solar_shape(forecast: SolarForecast) -> tuple[float, ...] | None:
    """The forecast's shape when the plan will use it: a real forecast total and a valid shape."""
    if forecast.forecast_kwh is None:
        return None
    return valid_shape(forecast.solar_shape)


def calculate_overnight_charge_target(
    inputs: ChargeInputs,
    forecast: SolarForecast,
    dt: datetime,
) -> ChargeDecision:
    """
    Calculate the optimal overnight charge target SoC.

    Uses a 48-slot (30-min) forward SoC simulation (PALM algorithm) to find the
    minimum overnight charge that keeps battery SoC above min_soc throughout the day.

    Algorithm parameters (CHARGE_* in const.py):
      CHARGE_PEAK_SOLAR_HOURS      — peak hours at full output for seasonal fallback
      CHARGE_SOLAR_USABLE_FRACTION — fraction of forecast we can realistically use for skip check
      CHARGE_SKIP_HEADROOM         — how far forecast must exceed fill before skipping
      CHARGE_STRONG_BUFFER         — SoC buffer added to skip_charge target
      CHARGE_EV_SOC_BONUS          — extra % added to target when EV is connected

    Skipping also needs the simulated day, run from the SoC expected at sunrise with no
    charge, to stay at or above the minimum SoC, and the battery to last until solar
    starts. That check uses the
    same window, inputs and minimum SoC as the night survival sensor (hours_until_solar
    and estimate_will_survive_night), so the plan never skips a charge the survival
    sensor calls Critical. inputs.solar_power_w tells it whether the sun is still up, and
    inputs.solar_end_minute when it is expected to set, which starts the window in daylight.
    """
    if inputs.battery_capacity_kwh <= 0:
        return _build_decision(inputs, _no_capacity_plan(inputs))
    seasons = inputs.seasons
    if dt.month in seasons.winter_months and not seasons.winter_uses_forecast:
        return _build_decision(inputs, _winter_plan(inputs, dt.month))

    resolved = _resolve_forecast(inputs, forecast, dt.month)
    day_after_kwh = corrected_day_after_kwh(forecast.forecast_kwh_d2, forecast.forecast_correction)
    tonight = _Tonight(
        inputs=inputs,
        min_soc=_seasonal_min_soc(inputs.min_soc, dt.month, seasons),
        forecast_kwh=resolved.kwh,
        forecast_source=resolved.source,
        forecast_kwh_d2=day_after_kwh,
        solar_shape=usable_solar_shape(forecast),
    )
    skip = _try_skip(tonight, dt)
    if skip.skips:
        return _build_decision(inputs, _skip_plan(tonight, skip.pause))
    return _build_decision(inputs, _simulated_plan(tonight, skip.blocked_note))


@dataclass(frozen=True)
class PlannedDay:
    """The solar day the charge plan simulates, built the way the plan builds it.

    seasonal_estimate is True when no forecast sensor gave a figure and the plan used the
    estimate from latitude. per_slot_load is True when the load follows the learned profile.
    """

    model: _SimulatedDay
    seasonal_estimate: bool
    per_slot_load: bool

    @property
    def forecast_kwh(self) -> float:
        return self.model.forecast_kwh

    def flows(self, start_soc_pct: float, floor_pct: float) -> DayFlows:
        """Grid import and export slot by slot from start_soc_pct, never below floor_pct."""
        return _simulate_flows(self.model, start_soc_pct, floor_pct)


def planned_day(inputs: ChargeInputs, forecast: SolarForecast, dt: datetime) -> PlannedDay | None:
    """The day calculate_overnight_charge_target simulates, with the same forecast and load.

    The forecast is resolved as the plan resolves it, with the accuracy correction and the
    cautious blend, also in a winter month whose plan does not read it. None without a battery
    capacity, or with no forecast and no seasonal fractions to estimate one from.
    """
    if inputs.battery_capacity_kwh <= 0:
        return None
    if forecast.forecast_kwh is None and not forecast.solar_fractions:
        return None
    resolved = _resolve_forecast(inputs, forecast, dt.month)
    return PlannedDay(
        model=_day_to_simulate(inputs, resolved.kwh, usable_solar_shape(forecast)),
        seasonal_estimate=forecast.forecast_kwh is None,
        per_slot_load=_profile_usable(inputs.load_profile),
    )


# ── Immersion divert decision ─────────────────────────────────────────────────


@dataclass(frozen=True)
class SurplusInputs:
    """Power flows that decide how much solar is left over."""

    solar_power_w: float
    house_load_w: float
    battery_power_w: float = 0.0
    immersion_on: bool = False
    immersion_power_w: float = 0.0


def available_surplus_w(inputs: SurplusInputs) -> float:
    """
    Solar power left over once the rest of the house and battery charging are served.

    house_load_w is the inverter's load reading. It is the inverter-side load and already
    includes the immersion's draw while it is on, so that draw is added back (capped at
    house_load_w). Without this the surplus collapses as soon as the element starts,
    and the next cycle switches it off again. Only positive battery_power_w (charging)
    is subtracted. The EV charger's draw is not added back.
    """
    own_draw_w = (
        min(max(0.0, inputs.immersion_power_w), max(0.0, inputs.house_load_w))
        if inputs.immersion_on
        else 0.0
    )
    return (
        inputs.solar_power_w
        - (inputs.house_load_w - own_draw_w)
        - max(0.0, inputs.battery_power_w)
    )


Verdict = tuple[bool, str]


@dataclass(frozen=True)
class PowerReadings:
    """Live power figures. None means the sensor is unavailable."""

    solar_power_w: float | None
    house_load_w: float | None
    battery_power_w: float | None
    battery_soc: float
    inverter_max_w: float
    immersion_power_w: float = 0.0


@dataclass(frozen=True)
class WaterState:
    """Hot water temperatures and the limits they are judged against."""

    temp: float | None
    target_temp: float
    min_temp: float
    hysteresis_c: float = 5.0
    temp_unavailable: bool = False


@dataclass(frozen=True)
class DivertPolicy:
    """The configured thresholds and rates for diverting surplus."""

    soc_threshold: int = SURPLUS_DIVERT_SOC_THRESHOLD
    min_surplus_w: float = SURPLUS_DIVERT_MIN_POWER_W
    battery_cycle_cost_per_kwh: float = 0.0
    export_rate: float = 0.0
    currency_symbol: str = DEFAULT_CURRENCY_SYMBOL


@dataclass(frozen=True)
class ImmersionRun:
    """Whether the element is on now, how long its inputs have been unavailable, and whether
    a switch to drive it is configured."""

    currently_on: bool = False
    unavailable_for_s: float = 0.0
    switch_configured: bool = True
    # True once a scheduled run has lasted its longest time (core/scheduled_run.py). The
    # scheduled decisions then step aside, so only solar surplus can keep the heater on.
    scheduled_capped: bool = False
    # True while the car and the house battery are both charging from the grid, or the battery is
    # about to. Scheduled grid heating waits for one of them to stop.
    grid_loads_charging: bool = False


@dataclass(frozen=True)
class CheapWindow:
    """Heating in the cheapest rate window: the opt-in, the window if it is open, the last run.

    open_label names the window while it is open and is None otherwise. heating_before is True
    when the previous cycle was heating in this window, so a run the heater cut short carries on.
    """

    enabled: bool = False
    open_label: str | None = None
    heating_before: bool = False


@dataclass(frozen=True)
class ImmersionInputs:
    power: PowerReadings
    water: WaterState
    policy: DivertPolicy = field(default_factory=DivertPolicy)
    run: ImmersionRun = field(default_factory=ImmersionRun)
    window: CheapWindow = field(default_factory=CheapWindow)
    ready: ReadyPlan = field(default_factory=ReadyPlan)


@dataclass(frozen=True)
class _Readings:
    """The three power sensors, all available."""

    solar_power_w: float
    house_load_w: float
    battery_power_w: float


@dataclass(frozen=True)
class _Surplus:
    net_w: float
    required_w: float
    at_capacity: bool

    @property
    def sufficient(self) -> bool:
        return self.net_w >= self.required_w or self.at_capacity


def _required_readings(power: PowerReadings) -> _Readings | None:
    if power.solar_power_w is None or power.house_load_w is None or power.battery_power_w is None:
        return None
    return _Readings(power.solar_power_w, power.house_load_w, power.battery_power_w)


def _missing_inputs(inputs: ImmersionInputs) -> list[str]:
    """Names of required decision inputs that are unavailable."""
    power = inputs.power
    missing = [
        name
        for name, value in (
            ("solar_power", power.solar_power_w),
            ("house_load", power.house_load_w),
            ("battery_power", power.battery_power_w),
        )
        if value is None
    ]
    if inputs.water.temp_unavailable:
        missing.append("immersion_temp")
    return missing


def _missing_input_decision(missing: list[str], run: ImmersionRun) -> Verdict:
    """Hold an already-running element for a bounded time, never start on missing data."""
    names = ", ".join(missing)
    if not run.currently_on:
        return False, f"Sensor unavailable ({names}), not starting"
    if run.unavailable_for_s < SENSOR_OUTAGE_HOLD_LIMIT_S:
        return True, f"Sensor unavailable ({names}), holding on"
    return False, (
        f"Sensor unavailable ({names}) for {run.unavailable_for_s:.0f}s, "
        f"hold limit {SENSOR_OUTAGE_HOLD_LIMIT_S}s reached, turning off"
    )


def _water_temperature_decision(water: WaterState) -> Verdict | None:
    """Legionella floor (always heat) and target ceiling (stop), or None when between."""
    if water.temp is None:
        return None
    if water.temp < water.min_temp:
        return True, (
            f"Water at {water.temp:.1f}°C — below minimum safe temperature "
            f"{water.min_temp:.0f}°C, heating regardless of surplus"
        )
    if water.temp >= water.target_temp:
        return False, f"Water already at {water.temp:.1f}°C (target {water.target_temp}°C)"
    return None


def _cheap_window_decision(inputs: ImmersionInputs) -> Verdict | None:
    """Heat to the target while the cheapest window is open, or None to defer to the surplus rule.

    Needs the opt-in, an open window and a water reading, so a missing sensor schedules nothing
    and an unavailable one is left to the outage rule. The battery and the power sensors do not
    matter, the energy comes from the grid at the cheapest rate. A fresh start waits for the
    water to cool by the restart gap. A heater that is on, or that was heating a moment ago
    and was cut short by its own timer, carries on to the target.
    """
    window, water = inputs.window, inputs.water
    if not window.enabled or window.open_label is None or water.temp is None:
        return None
    if inputs.run.scheduled_capped:
        return None
    carrying_on = inputs.run.currently_on or window.heating_before
    starts_below = water.target_temp if carrying_on else water.target_temp - water.hysteresis_c
    if water.temp >= starts_below:
        return None
    return True, (
        f"Cheapest rate window ({window.open_label}): heating from {water.temp:.1f}°C "
        f"to {water.target_temp:.0f}°C"
    )


def _ready_decision(inputs: ImmersionInputs) -> Verdict | None:
    """Heat now to have the water at its target by the next ready time, or None to defer."""
    plan, water = inputs.ready, inputs.water
    if not plan.heat_now or plan.ready_time is None or water.temp is None:
        return None
    if inputs.run.scheduled_capped:
        return None
    late = "" if plan.expected_ready else ", too late to be ready in full"
    return True, (
        f"Heating to be ready by {plan.ready_time:%H:%M}: water at {water.temp:.1f}°C, "
        f"target {water.target_temp:.0f}°C{late}"
    )


def _assess_surplus(inputs: ImmersionInputs, readings: _Readings) -> _Surplus:
    """Once on, the element stays on while the surplus is no worse than -min_surplus_w."""
    power, policy = inputs.power, inputs.policy
    net_w = available_surplus_w(
        SurplusInputs(
            readings.solar_power_w,
            readings.house_load_w,
            readings.battery_power_w,
            inputs.run.currently_on,
            power.immersion_power_w,
        )
    )
    clipping_w = power.inverter_max_w * CLIPPING_THRESHOLD_PERCENT / 100
    is_clipping = readings.solar_power_w >= clipping_w
    return _Surplus(
        net_w=net_w,
        required_w=-policy.min_surplus_w if inputs.run.currently_on else policy.min_surplus_w,
        at_capacity=is_clipping and power.battery_soc >= policy.soc_threshold,
    )


def _cycle_cost_block(policy: DivertPolicy) -> Verdict | None:
    cycle_cost = policy.battery_cycle_cost_per_kwh
    if cycle_cost > 0 and 0 < policy.export_rate < cycle_cost:
        symbol = policy.currency_symbol
        return False, (
            f"Export rate {policy.export_rate:.4f} {symbol}/kWh is below battery cycle cost "
            f"{cycle_cost:.4f} {symbol}/kWh — not worth cycling"
        )
    return None


def _restart_block(water: WaterState, run: ImmersionRun) -> Verdict | None:
    """Surplus is available, but only restart once the water has cooled enough."""
    if water.temp is not None and not run.currently_on:
        turn_on_below = water.target_temp - water.hysteresis_c
        if water.temp >= turn_on_below:
            return False, (
                f"Water at {water.temp:.1f}°C — will restart below {turn_on_below:.0f}°C"
            )
    return None


def _short_surplus_reason(surplus: _Surplus) -> str:
    """Say in plain words why the spare solar is not enough.

    A negative figure is not a fault: the house uses more than the panels make. A heater that
    is already on may run on a deficit up to the limit, so its limit is a negative figure too.
    """
    if surplus.required_w < 0:
        return (
            f"Not enough spare solar: the house is using {-surplus.net_w:.0f} W more than "
            f"the panels make (the heater turns off past {-surplus.required_w:.0f} W)"
        )
    if surplus.net_w < 0:
        return (
            f"Not enough spare solar: the house is using {-surplus.net_w:.0f} W more than "
            f"the panels make (needs {surplus.required_w:.0f} W spare)"
        )
    return f"Not enough spare solar: {surplus.net_w:.0f} W spare, needs {surplus.required_w:.0f} W"


def _surplus_decision(inputs: ImmersionInputs, readings: _Readings) -> Verdict:
    power = inputs.power
    if power.battery_soc < inputs.policy.soc_threshold:
        return False, (
            f"Battery SoC {power.battery_soc:.0f}% below threshold {inputs.policy.soc_threshold}%"
        )
    surplus = _assess_surplus(inputs, readings)
    if not surplus.sufficient:
        return False, _short_surplus_reason(surplus)
    blocked = _cycle_cost_block(inputs.policy) or _restart_block(inputs.water, inputs.run)
    if blocked is not None:
        return blocked
    if surplus.at_capacity:
        return True, (
            f"Inverter at capacity ({readings.solar_power_w:.0f}W), "
            f"battery {power.battery_soc:.0f}% — diverting to immersion"
        )
    return True, (
        f"Solar surplus {surplus.net_w:.0f}W available, battery at {power.battery_soc:.0f}%"
    )


def scheduled_heating_wanted(inputs: ImmersionInputs) -> bool:
    """Whether scheduled heating wants the heater, leaving out a limit that has been reached."""
    open_run = replace(inputs, run=replace(inputs.run, scheduled_capped=False))
    return _cheap_window_decision(open_run) is not None or _ready_decision(open_run) is not None


def _capped_reason(inputs: ImmersionInputs, verdict: Verdict) -> Verdict:
    """The reason for an off verdict that is only because a scheduled run reached its limit."""
    if inputs.run.scheduled_capped and not verdict[0] and scheduled_heating_wanted(inputs):
        return False, "Scheduled heating stopped: the run reached its longest time"
    return verdict


WAIT_FOR_CHARGING_REASON = (
    "Scheduled heating is waiting: the car and the house battery are charging from the grid"
)


def should_divert_to_immersion(inputs: ImmersionInputs) -> Verdict:
    """
    Decide whether to turn on the immersion heater.

    Returns (should_divert, reason).

    While the car and the house battery are both charging from the grid, scheduled grid heating
    (rules 2a and 2b below) waits, so the three loads do not run on the supply together. It starts
    when either one stops. Solar surplus and the legionella minimum are not held back.
    """
    waiting = inputs.run.grid_loads_charging and scheduled_heating_wanted(inputs)
    if waiting:
        inputs = replace(inputs, window=CheapWindow(), ready=ReadyPlan())
    verdict = _divert_verdict(inputs)
    return (False, WAIT_FOR_CHARGING_REASON) if waiting and not verdict[0] else verdict


def _divert_verdict(inputs: ImmersionInputs) -> Verdict:
    """
    The rules for the immersion heater, in order.

    Algorithm:
      0. Never divert when there is no switch to drive the element
      1. Always heat if below legionella minimum temperature (ignores hysteresis)
      2. Turn off when target temperature is reached
      2a. While the cheapest rate window is open and the user has opted in, heat to the
         target whatever the solar surplus and battery level (see _cheap_window_decision)
      2b. When the ready-by plan wants the heater now, heat to the target (see
         core/immersion_ready.py), also whatever the surplus
      2c. A scheduled run that has lasted its longest time stops 2a and 2b from wanting the
         heater (see core/scheduled_run.py). Solar surplus can still keep it on.
      3. If a required input is missing (None solar, house load or battery power,
         or water.temp_unavailable): never start on missing data. If already on,
         hold on while run.unavailable_for_s is below SENSOR_OUTAGE_HOLD_LIMIT_S, then
         turn off. The caller measures unavailable_for_s so this function stays pure.
      4. Hysteresis: if currently off, only restart once water cools to
         (target - hysteresis_c); if currently on, keep running until target
      5. Never heat if battery SoC is below soc_threshold
      6. Start when available surplus >= min_surplus_w. Once on, stay on while
         the available surplus (with the element's own draw added back) is
         >= -min_surplus_w.
      7. Heat if inverter is clipping (at capacity) and battery is charged

    The hysteresis band prevents rapid on/off cycling near the target temperature.
    With defaults of target=55°C and hysteresis=5°C: turns off at 55°C and will
    not restart until water drops below 50°C.
    """
    if not inputs.run.switch_configured:
        return False, "No immersion switch configured"
    temperature_decision = _water_temperature_decision(inputs.water)
    if temperature_decision is not None:
        return temperature_decision
    window_decision = _cheap_window_decision(inputs)
    if window_decision is not None:
        return window_decision
    ready_decision = _ready_decision(inputs)
    if ready_decision is not None:
        return ready_decision
    readings = _required_readings(inputs.power)
    missing = _missing_inputs(inputs)
    if missing or readings is None:
        return _capped_reason(inputs, _missing_input_decision(missing, inputs.run))
    return _capped_reason(inputs, _surplus_decision(inputs, readings))


# ── Appliance timing suggestion ───────────────────────────────────────────────


@dataclass(frozen=True)
class SiteReadings:
    """Live power and battery figures at the site."""

    solar_power_w: float
    house_load_w: float
    battery_soc: float
    battery_power_w: float


@dataclass(frozen=True)
class ApplianceRequest:
    name: str
    power_w: float


@dataclass(frozen=True)
class RateContext:
    """The current import rate, its period name, and the export rate to compare it with."""

    period_name: str
    rate: float
    export_rate: float
    currency_symbol: str = DEFAULT_CURRENCY_SYMBOL


def _too_expensive_reason(appliance: ApplianceRequest, rates: RateContext) -> str:
    cost = (appliance.power_w / 1000) * rates.rate
    return (
        f"Not recommended: {appliance.name} would cost "
        f"~{rates.currency_symbol}{cost:.3f} "
        f"at current {rates.period_name} rate. Wait for solar surplus or cheap rate."
    )


def suggest_appliance_run(
    site: SiteReadings,
    appliance: ApplianceRequest,
    rates: RateContext,
) -> Verdict:
    """
    Suggest whether now is a good time to run a high-load appliance.

    Returns (recommended, reason).

    Recommends if:
      - There is enough solar surplus to power the appliance (free to run)
      - Battery is at APPLIANCE_MIN_BATTERY_SOC and rate is near export rate
    Does not recommend if the current rate is more than APPLIANCE_RATE_THRESHOLD
    times the export rate.
    """
    net_surplus_w = available_surplus_w(
        SurplusInputs(site.solar_power_w, site.house_load_w, site.battery_power_w)
    )
    symbol = rates.currency_symbol
    rate_ceiling = rates.export_rate * APPLIANCE_RATE_THRESHOLD

    if net_surplus_w >= appliance.power_w:
        saving = (appliance.power_w / 1000) * rates.rate
        return True, (
            f"Good time to run {appliance.name}: {net_surplus_w:.0f}W surplus available. "
            f"Running now saves ~{symbol}{saving:.3f} vs grid rate."
        )

    if site.battery_soc >= APPLIANCE_MIN_BATTERY_SOC and rates.rate <= rate_ceiling:
        return True, (
            f"Acceptable time to run {appliance.name}: battery at {site.battery_soc:.0f}%, "
            f"currently on {rates.period_name} rate ({symbol}{rates.rate:.4f}/kWh)."
        )

    if rates.rate > rate_ceiling:
        return False, _too_expensive_reason(appliance, rates)

    return False, f"No strong reason to run {appliance.name} right now."


# ── EV charger decisions ──────────────────────────────────────────────────────


# The mode to set, or None for no change, and the reason.
ModeChoice = tuple[str | None, str]


@dataclass(frozen=True)
class EVRequest:
    """What asks the charger for a mode besides the solar surplus.

    scheduled: the clock is inside the owner's charge window. It wins over everything else.
    charge_now: the owner's Charge Now switch, which asks for the grid mode outside the window.
    pause: the owner's Pause switch, which asks for the stop mode outside the window.
    grid_held: this integration put the charger in its grid mode, so it takes it out again when
    nothing asks for it. A charger the owner put in that mode by hand is left alone.
    """

    scheduled: bool = False
    charge_now: bool = False
    pause: bool = False
    grid_held: bool = False


def _is_in(charger: EVCharger, mode: str | None) -> bool:
    return mode is not None and (charger.charge_mode or "").strip().lower() == mode.lower()


def _scheduled_choice(charger: EVCharger, grid_mode: str) -> ModeChoice:
    """Inside the charge window a plugged-in car gets the grid mode and nothing else decides."""
    if not charger.is_plugged_in:
        return None, "EV not connected"
    if _is_in(charger, grid_mode):
        return None, f"Charge window, already charging in {grid_mode}"
    return grid_mode, f"Charge window — switching to {grid_mode} to charge the car"


def _owner_choice(
    charger: EVCharger, request: EVRequest, grid_mode: str | None
) -> ModeChoice | None:
    """What the owner's Pause and Charge now switches ask for outside the charge window."""
    stop_mode = charger.stop_mode()
    if request.pause:
        if stop_mode is None:
            return None, f"Pause needs a Stopped mode, which {charger.display_name} does not offer"
        if _is_in(charger, stop_mode):
            return None, f"Paused by you, already {stop_mode}"
        return stop_mode, f"Paused by you — switching to {stop_mode}"
    if request.charge_now and charger.is_plugged_in and grid_mode is not None:
        if _is_in(charger, grid_mode):
            return None, f"Charge now is on, already charging in {grid_mode}"
        return grid_mode, f"Charge now is on — switching to {grid_mode} to charge the car"
    return None


def _window_over_choice(
    charger: EVCharger, request: EVRequest, grid_mode: str | None
) -> ModeChoice | None:
    """Take a charger this integration put in its grid mode out of it, once, when nothing asks."""
    if not (request.grid_held and _is_in(charger, grid_mode)):
        return None
    back = charger.surplus_mode()
    if back is None:
        return None, f"{charger.display_name} offers no surplus-only mode, so its mode is left"
    return back, f"Charge window over — back to {back}"


def decide_ev_charger_action(
    charger: EVCharger,
    battery_soc: float,
    solar_surplus_w: float,
    request: EVRequest | None = None,
) -> tuple[str | None, str]:
    """
    Decide what mode the EV charger should be in.

    Returns (target_mode_or_None, reason).

    Rules (in priority order):
      1. Inside the owner's charge window → the grid mode (Fast on a Zappi) for a plugged-in
         car, whatever the Pause and Charge now switches say. Nothing else changes the mode.
      2. The owner asked to pause and the charger has a stop mode → that mode
      3. The owner asked to charge now and a car is plugged in → the grid mode
      4. This integration put the charger in its grid mode and nothing asks for it any more →
         the surplus-only mode, once
      5. No plugged-in vehicle → no change
      6. Surplus below EV_CHARGER_MIN_POWER_W (the charger cannot start) → no change
      7. A charger with a surplus-only mode (Eco+ on a Zappi, Solar on a GivEnergy charger)
         that is not already in it → switch to that mode, never to a stop, pause, fast or grid mode
      8. Otherwise → no change
    """
    request = request or EVRequest()
    grid_mode = charger.cheap_rate_mode()
    if request.scheduled and grid_mode is not None:
        return _scheduled_choice(charger, grid_mode)
    if (choice := _owner_choice(charger, request, grid_mode)) is not None:
        return choice
    if (choice := _window_over_choice(charger, request, grid_mode)) is not None:
        return choice
    if not charger.is_plugged_in:
        return None, "EV not connected"
    return _surplus_choice(charger, battery_soc, solar_surplus_w)


def _surplus_choice(charger: EVCharger, battery_soc: float, solar_surplus_w: float) -> ModeChoice:
    """The surplus-only mode when the spare solar can start a charge, else no change."""
    # Minimum power guard: OCPP chargers will not start below 6A (1,380W at 230V).
    # Sending an Eco+ command when surplus is below this threshold wastes a register
    # write and causes the charger to oscillate at the threshold boundary.
    if solar_surplus_w < EV_CHARGER_MIN_POWER_W:
        return None, (
            f"Surplus {solar_surplus_w:.0f}W below charger minimum {EV_CHARGER_MIN_POWER_W}W — "
            f"not starting"
        )

    if charger.brand in SURPLUS_MODE_DEFAULTS:
        target = charger.surplus_mode()
        if target is None:
            return None, (
                f"{charger.display_name} offers no surplus-only mode, so its mode is left as it is"
            )
        if _is_in(charger, target):
            return None, f"Already in {target} with {solar_surplus_w:.0f}W surplus"
        return target, (
            f"Solar surplus {solar_surplus_w:.0f}W available, battery at "
            f"{battery_soc:.0f}% — switching to {target} to absorb surplus"
        )

    return None, (
        f"Battery SoC {battery_soc:.0f}% OK, surplus {solar_surplus_w:.0f}W — no action needed"
    )
