#!/usr/bin/env python3
"""Generate docs/sensors.md from the sensor descriptions in sensor_descriptions/.

The sensor facts (name, key, unit, device class, state class, enabled by
default, midnight reset) are read from the source with ``ast`` and from
``translations/en.json``, so the table follows the code. Home Assistant is
not imported.

The one hand-written part is the "What it reports" column. It lives in
DESCRIPTIONS below. A sensor with no entry gets an empty cell, so a new
sensor never breaks the generator.

Usage:
    python scripts/gen_sensor_docs.py            # rewrite docs/sensors.md
    python scripts/gen_sensor_docs.py --check    # exit 1 if the file is out of date
    python scripts/gen_sensor_docs.py --stdout   # print instead of writing
"""

from __future__ import annotations

import argparse
import ast
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT / "custom_components" / "givenergy_inverter_manager"
DESCRIPTIONS_DIR = PKG / "sensor_descriptions"
EN_JSON = PKG / "translations" / "en.json"
OUTPUT = ROOT / "docs" / "sensors.md"

DESCRIPTION_CLASS = "GivEnergyManagerSensorDescription"
TABLE_NAME = "SENSOR_DESCRIPTIONS"

UNITS = {
    "WATT": "W",
    "KILO_WATT_HOUR": "kWh",
    "PERCENTAGE": "%",
    "CELSIUS": "°C",
    "CURRENCY_UNIT": "currency",
}

# Group order. Each sensor lands in the first group that claims it: an exact
# key in KEY_GROUPS, then a key suffix in SUFFIX_GROUPS, else "Other".
GROUPS: dict[str, str] = {
    "Live power and flow": (
        "Updated every 30 seconds. Power values are in watts. Grid Power is positive when "
        "importing."
    ),
    "Tariff and rate": "Read from the tariff you configured. See [Tariff](tariff.md).",
    "Energy today": (
        "Accumulated since local midnight. They report `last_reset` as the most recent midnight. "
        "See [Long-term statistics](long-term-statistics.md)."
    ),
    "Cost and savings today": (
        "Money sensors use the currency symbol you chose in the tariff. A cost, earning, bill or "
        "saving total shows two decimals. A rate per kWh shows its own precision."
    ),
    "Efficiency today": "Percentages worked out from today's totals.",
    "Bill": "Estimates for the current bill period. See [Tariff](tariff.md#bill-line-items).",
    "Battery": "Health, wear and state of the battery.",
    "Charge plan and overnight outlook": "Outputs of the overnight charge calculation.",
    "Immersion": (
        "Output of the immersion divert rule, the water temperature and the alternative water "
        "heating advice. The water temperature sensor exists only with a temperature sensor set. "
        "The cheapest source sensor exists only with alternative water heating on, a cost set "
        "and an immersion switch set."
    ),
    "EV charger": (
        "These sensors exist only while a supported charger is discovered, and appear when "
        "discovery first finds one. The ones marked `EV charger needed` are unavailable "
        "while the charger is not reporting."
    ),
    "Car": (
        "These sensors exist only while a car is set up under Configure, EV charger. They read "
        "the car's own entities and only report. Nothing here changes the charge plan yet. They "
        "show as unavailable until the first car reading."
    ),
    "Solar forecast": "Needs a forecast sensor in the options to be meaningful.",
    "Carbon intensity": "Needs a carbon intensity sensor in the options.",
    "Yesterday": (
        "Yesterday's totals, copied from today's accumulator at midnight. They have no state "
        "class, so Home Assistant keeps no long-term statistics for them."
    ),
    "This week": "Resets at midnight on Monday. Reports `last_reset` as the start of the week.",
    "This month": (
        "Resets at midnight on the bill start day chosen at setup. Reports `last_reset` as the "
        "start of the bill period."
    ),
    "This year and trailing 12 months": (
        "Year sensors reset at midnight on 1 January and report `last_reset` as the start of the "
        "year. Trailing 12-month sensors add up the last 12 completed bill periods and have no "
        "state class."
    ),
    "HTML reports": (
        "The state is a one-line summary. The `html` attribute holds a styled report for a "
        "Markdown card. See [Dashboard](dashboard.md#html-report-cards)."
    ),
    "Dry run and diagnostics": "",
    "Other": "",
}

KEY_GROUPS: dict[str, str] = {
    **dict.fromkeys(
        (
            "solar_power",
            "battery_soc",
            "battery_power",
            "immersion_power",
            "grid_power",
            "house_load",
            "rest_of_house_load",
            "grid_power_direction",
            "solar_power_pct_of_max",
            "net_solar_surplus_w",
            "battery_power_direction",
            "is_clipping",
            "inverter_temperature",
            "inverter_temperature_status",
        ),
        "Live power and flow",
    ),
    **dict.fromkeys(
        (
            "current_rate",
            "current_rate_period",
            "live_grid_cost_rate",
            "next_cheap_rate_start",
            "hours_to_cheap_rate",
            "plan_rank",
            "cheapest_plan_saving",
            "cheapest_rate",
            "cheapest_rate_period",
            "is_on_cheapest_rate",
            "is_on_base_rate",
            "minutes_remaining_in_period",
            "rate_savings_vs_daytime",
            "avg_import_rate_today",
            "avg_import_rate_this_week",
            "avg_import_rate_this_month",
        ),
        "Tariff and rate",
    ),
    **dict.fromkeys(
        (
            "solar_today",
            "import_today",
            "grid_to_battery_today",
            "export_today",
            "house_kwh_today",
            "zappi_today",
            "immersion_today",
            "battery_charge_kwh_today",
            "battery_discharge_kwh_today",
            "battery_throughput_kwh_today",
            "import_kwh_cheap_today",
            "import_kwh_peak_today",
            "immersion_solar_kwh_today",
            "self_consumed_kwh_today",
            "missed_solar_today",
            "inverter_derating_today_minutes",
        ),
        "Energy today",
    ),
    **dict.fromkeys(
        (
            "import_cost_today",
            "export_earnings_today",
            "zappi_cost_today",
            "house_cost_today",
            "immersion_cost_today",
            "import_cost_cheap_today",
            "import_cost_peak_today",
            "immersion_savings_today",
            "saving_vs_grid_today",
            "net_saving_today",
            "net_position_today",
            "cost_without_solar_today",
        ),
        "Cost and savings today",
    ),
    **dict.fromkeys(
        (
            "self_sufficiency",
            "solar_share",
            "self_consumption",
            "peak_import_fraction_today",
            "solar_capture_efficiency_today",
            "battery_roundtrip_efficiency_today",
        ),
        "Efficiency today",
    ),
    **dict.fromkeys(
        (
            "accrued_bill",
            "projected_bill",
            "bill_without_solar",
            "days_remaining_in_period",
            "days_in_period",
        ),
        "Bill",
    ),
    **dict.fromkeys(
        (
            "battery_cycles",
            "battery_remaining_life",
            "days_since_full_charge",
            "battery_years_remaining",
            "battery_usable_capacity_kwh",
            "battery_kwh_available",
            "battery_state",
            "battery_cycle_cost_per_kwh",
            "battery_life_consumed_today",
            "battery_throughput_budget_pct",
            "battery_throughput_budget_status",
            "register_write_count",
        ),
        "Battery",
    ),
    **dict.fromkeys(
        (
            "overnight_charge_target",
            "overnight_charge_reason",
            "overnight_charge_window",
            "overnight_charge_cost",
            "tomorrow_outlook",
            "estimated_soc_at_sunrise",
            "estimated_soc_at_sunrise_with_charge",
            "night_survival_reason",
            "night_survival_confidence",
            "cheap_rate_floor_status",
        ),
        "Charge plan and overnight outlook",
    ),
    **dict.fromkeys(
        (
            "immersion_divert_reason",
            "immersion_status",
            "immersion_water_temperature",
            "immersion_lower_water_temperature",
            "water_heating_cheapest_source",
            "immersion_run_limit",
            "water_heating_ready_by_trigger",
            "water_heating_low_water_trigger",
        ),
        "Immersion",
    ),
    **dict.fromkeys(
        (
            "ev_charger_state",
            "ev_power",
            "ev_session_energy",
            "ev_session_cost",
            "ev_km_charged_today",
            "ev_cost_per_km_today",
            "ev_draining_battery",
            "ev_protection_reason",
            "ev_charging_plan",
            "ev_charging_window",
            "ev_charging_source",
            "ev_solar_surplus_available",
        ),
        "EV charger",
    ),
    **dict.fromkeys(
        (
            "car_plug_status",
            "car_battery_level",
            "car_charging_power",
            "car_at_home",
        ),
        "Car",
    ),
    **dict.fromkeys(
        (
            "solar_forecast_kwh_today",
            "solar_forecast_raw_today",
            "solar_actual_vs_forecast_pct",
            "yesterday_forecast_accuracy_pct",
            "forecast_accuracy_7day_avg_pct",
        ),
        "Solar forecast",
    ),
    **dict.fromkeys(("carbon_intensity", "carbon_intensity_status"), "Carbon intensity"),
    **dict.fromkeys(
        (
            "today_summary",
            "charge_plan",
            "week_summary",
            "tariff_in_use",
            "bill_audit",
            "previous_bill_audit",
        ),
        "HTML reports",
    ),
    **dict.fromkeys(
        (
            "dry_run_active",
            "dry_run_last_skipped",
            "charge_target_conflict",
            "active_repairs",
            "setup_progress",
            "integration_version",
        ),
        "Dry run and diagnostics",
    ),
    "net_position_this_month": "This month",
}

SUFFIX_GROUPS: tuple[tuple[str, str], ...] = (
    ("_yesterday", "Yesterday"),
    ("_this_week", "This week"),
    ("_this_month", "This month"),
    ("_this_year", "This year and trailing 12 months"),
    ("_trailing_12m", "This year and trailing 12 months"),
)

_WITHOUT_SOLAR = (
    "What the house used would have cost from the grid at the rates in force when it was used, "
    "with the supplier discount and VAT, as Import Cost prices what was imported."
)

DESCRIPTIONS: dict[str, str] = {
    "solar_power": "Current solar generation.",
    "battery_soc": "Battery state of charge.",
    "battery_power": "Positive while charging, negative while discharging.",
    "immersion_power": "Configured element wattage while the immersion switch is on, else 0.",
    "grid_power": "Positive while importing, negative while exporting.",
    "house_load": "House load as read from the GivTCP load sensor.",
    "rest_of_house_load": "House load minus EV charger power and immersion power, floored at 0.",
    "grid_power_direction": "Importing, Exporting or Balanced (within 50 W of zero).",
    "solar_power_pct_of_max": "Solar power as a percentage of the configured inverter maximum.",
    "net_solar_surplus_w": (
        "Smoothed solar power minus house load, with the immersion's own draw added back, "
        "floored at 0. Battery charging is not subtracted. Drives the EV signals."
    ),
    "battery_kwh_available": "Battery state of charge times the configured capacity.",
    "battery_power_direction": "Charging, Discharging or Idle (within 50 W of zero).",
    "is_clipping": "`clipping` at or above 95% of the inverter maximum, else `normal`.",
    "inverter_temperature": (
        "Reading of the GivTCP inverter temperature entity, from the one stored at setup "
        "or found from the inverter serial."
    ),
    "inverter_temperature_status": (
        "Normal, Warm (60 °C or more), Derating (65 °C or more), Critical (75 °C or more) "
        "or Unknown."
    ),
    "current_rate": "Unit import rate in force now.",
    "current_rate_period": "Name of the active period, or the base rate name.",
    "live_grid_cost_rate": (
        "Cost per hour of the current grid flow. Positive when spending, negative when earning."
    ),
    "next_cheap_rate_start": (
        "Start time (HH:MM) of the next period cheaper than the base rate, or Now. "
        "The `summary` attribute adds the wait, such as `23:00 (in 8 h 56 min)`, or the time "
        "until cheap rates end, such as `Now (ends in 5 h 30 min)`. The end is that of the whole "
        "run of periods cheaper than the base rate, so a cheaper period inside a longer one does "
        "not cut it short. Absent on a tariff with no cheap period."
    ),
    "hours_to_cheap_rate": (
        "Hours until a period cheaper than the base rate starts. 0 while one is active."
    ),
    "plan_rank": (
        "Where your tariff ranks among the plans in the tariff store, 1 being the cheapest,"
        " priced over your last whole bill. Updates daily."
    ),
    "cheapest_plan_saving": (
        "What the cheapest plan in the store would have saved over your last whole bill."
        " 0 when yours is the cheapest."
    ),
    "cheapest_rate": "Lowest rate across the base rate and all periods.",
    "cheapest_rate_period": "Name of the cheapest rate.",
    "is_on_cheapest_rate": "yes when the current rate is the cheapest and a timed period exists.",
    "is_on_base_rate": "yes when no timed period is active.",
    "minutes_remaining_in_period": (
        "Minutes until the current rate period ends. On the base rate, minutes until the next "
        "timed period starts."
    ),
    "rate_savings_vs_daytime": "Base rate minus current rate, floored at 0.",
    "avg_import_rate_today": "Import cost divided by imported kWh. Empty when nothing imported.",
    "avg_import_rate_this_week": "Import cost divided by imported kWh this week.",
    "avg_import_rate_this_month": "Import cost divided by imported kWh this month.",
    "solar_today": "Solar generated. Uses the GivTCP daily counter when present.",
    "import_today": "Grid import. Uses the GivTCP daily counter when present.",
    "grid_to_battery_today": (
        "Part of Grid Import Today that charged the battery. Uses GivTCP's AC charge counter. "
        "Unavailable when that counter is missing."
    ),
    "export_today": "Grid export. Uses the GivTCP daily counter when present.",
    "house_kwh_today": "House consumption. Uses the GivTCP load counter when present.",
    "zappi_today": "Energy delivered to the EV charger, from charger power.",
    "immersion_today": "Immersion energy, from the configured wattage while the switch is on.",
    "battery_charge_kwh_today": "Energy into the battery. Uses the GivTCP counter when present.",
    "battery_discharge_kwh_today": (
        "Energy out of the battery. Uses the GivTCP counter when present."
    ),
    "battery_throughput_kwh_today": "Battery energy in plus out.",
    "import_kwh_cheap_today": "Energy imported while a timed rate period was active.",
    "import_kwh_peak_today": (
        "Energy imported while no timed rate period was active, so at the base rate. "
        "With no timed rate period set, all import."
    ),
    "immersion_solar_kwh_today": "Solar energy that went to the immersion.",
    "self_consumed_kwh_today": "Solar generated minus exported, floored at 0.",
    "missed_solar_today": (
        "Export while the battery was at 99% or more and no EV or immersion load was on. "
        "Stays 0 until an immersion switch is set or an EV charger is found."
    ),
    "inverter_derating_today_minutes": "Minutes with the inverter at 65 °C or more.",
    "import_cost_today": "Import cost after the supplier discount and VAT.",
    "export_earnings_today": "Exported kWh times the export rate.",
    "zappi_cost_today": (
        "Import cost attributed to the EV charger, after the supplier discount and VAT. "
        "Standing charge and levy are not included, so it is higher than the EV energy "
        "times the bare rate by the discount and VAT factor."
    ),
    "house_cost_today": (
        "Import cost attributed to the rest of the house, after the supplier discount and VAT. "
        "Includes grid energy stored in the battery."
    ),
    "immersion_cost_today": (
        "Import cost attributed to the immersion, after the supplier discount and VAT. "
        "Estimated from the configured wattage while the switch is on."
    ),
    "import_cost_cheap_today": "Import cost while a timed rate period was active.",
    "import_cost_peak_today": (
        "Import cost while no timed rate period was active, so at the base rate. "
        "With no timed rate period set, all import cost."
    ),
    "immersion_savings_today": (
        "Diverted solar kWh times (current rate minus export rate). It counts solar only, not "
        "what the heater draws from the grid. See Immersion Cost Today for that."
    ),
    "saving_vs_grid_today": (
        "House load priced at the rate in force when it ran, minus net import cost "
        "(import cost minus export earnings), plus the value of the change in the energy the "
        "battery holds since midnight. The `stored_energy_value` and `stored_energy_change_kwh` "
        "attributes show that last part, so the figure can be checked by hand. "
        "See [Concepts](concepts.md#saving-and-the-energy-in-the-battery)."
    ),
    "net_saving_today": (
        "Saving vs Grid minus battery wear. Wear is 0 unless battery cost is set. "
        "It carries the same `stored_energy_value` and `stored_energy_change_kwh` attributes."
    ),
    "net_position_today": "Export earnings minus import cost.",
    "self_sufficiency": (
        "Share of the house load, EV and immersion included, that did not come from the grid "
        "at the time. Grid energy stored in the battery is not counted against it. Attributes "
        "show the kWh behind the figure and the `basis`."
    ),
    "solar_share": (
        "Share of consumption met by solar generated and kept on site (generation minus export, "
        "battery storage included). Grid import and battery discharge do not count. "
        "0 with no consumption."
    ),
    "self_consumption": "Share of today's solar that was not exported. 0 with no solar.",
    "peak_import_fraction_today": (
        "Share of today's import that was at the base rate. 100 once anything is imported "
        "with no timed rate period set."
    ),
    "solar_capture_efficiency_today": "Solar generated minus missed solar, as a share of solar.",
    "battery_roundtrip_efficiency_today": (
        "Energy out of the battery divided by energy in. Unknown until at least 2 kWh has gone "
        "both in and out today, because earlier in the day the battery still holds energy "
        "charged overnight."
    ),
    "accrued_bill": (
        "Bill so far this period: energy less the supplier saving, standing charge and PSO levy, "
        "VAT, minus export earnings."
    ),
    "projected_bill": "Accrued bill spread over the whole bill period.",
    "bill_without_solar": (
        "The same bill for the same use with no solar and no battery: all the house used, at the "
        "rates in force when it was used, with the standing charge, PSO levy and VAT, and no "
        "export credit. Compare with Accrued Bill."
    ),
    "cost_without_solar_today": _WITHOUT_SOLAR,
    "cost_without_solar_this_week": _WITHOUT_SOLAR,
    "cost_without_solar_this_month": _WITHOUT_SOLAR,
    "bill_audit": (
        "The bill period day by day, as a bill. The `html` attribute holds the tables and the "
        "bill beside the same bill with no solar or battery. `bill_table` and `days_table` hold "
        "the bill and the days as tables that fill a markdown card."
    ),
    "previous_bill_audit": (
        "The same for the bill period that ended last, from its archive. `summary_table` is "
        "its bill as a table that fills a markdown card and `period` its dates."
    ),
    "days_remaining_in_period": "Days left in the bill period after today.",
    "days_in_period": "Day of the bill period, 1 on the bill start day.",
    "battery_cycles": (
        "Equivalent full cycles (capacity discharged once). The GivTCP BMS counter when it "
        "exists, otherwise falls in SoC divided by 100."
    ),
    "battery_remaining_life": "100 minus total cycles as a share of 6000 rated cycles.",
    "days_since_full_charge": "Days since the battery last reached 99% or more.",
    "battery_years_remaining": (
        "Rated cycles left divided by the average cycles per day. Empty for the first 7 days."
    ),
    "battery_usable_capacity_kwh": "Configured capacity times remaining life.",
    "battery_state": "Discharging, Full (99% or more), Charging or Idle.",
    "battery_cycle_cost_per_kwh": (
        "Battery cost divided by (2 x capacity x 6000). Empty when battery cost is 0."
    ),
    "battery_life_consumed_today": (
        "Today's throughput as a share of (2 x capacity x 6000 cycles)."
    ),
    "battery_throughput_budget_pct": (
        "Today's throughput as a share of the daily budget. Empty when the budget is 0."
    ),
    "battery_throughput_budget_status": "OK, High (80% or more) or Over budget.",
    "register_write_count": (
        "Lifetime writes sent to GivTCP. Saved and kept across restarts. The `recent_writes` "
        "attribute lists the latest writes and outside changes to the charge target and window."
    ),
    "overnight_charge_target": (
        "Tonight's target after overrides and the configured cap. Holds its value until the "
        "calculated target moves 5 points or more, and for an hour after it last changed. A move "
        "of 15 points or more shows at once. On a skipped night it shows the minimum SoC that is "
        "written to the inverter. Reads unknown outside the evening and night (see When the "
        "overnight plan is shown)."
    ),
    "overnight_charge_reason": (
        "Why that target was chosen. Changes only when the target does, and never says skipping "
        "while a charge is running. Attributes report the "
        "forecast accuracy correction: `accuracy_status` (for example `Waiting for data: 3 of 5 "
        "days`), `accuracy_applied`, `accuracy_measured_factor`, `accuracy_applied_factor`, "
        "`accuracy_usable_days`, `accuracy_days_needed` and `accuracy_days_stored`. Reads "
        "unknown outside the evening and night."
    ),
    "overnight_charge_window": (
        "The charge window written to slot 1, sized to the plan. The end holds until the plan "
        "moves it 15 minutes or more and the shown end has stood for an hour, or 45 minutes or "
        "more at once. Attributes: `window_start`, `window_end`, `window_extended`, "
        "`expected_kwh` and `expected_finish`. Reads unknown outside the evening and night."
    ),
    "overnight_charge_cost": (
        "kWh from the SoC up to the target that is written, after the cap or a manual "
        "override, times the cheapest rate, before discount and VAT. When the charge window "
        "is longer than the cheapest period, the energy after it is priced at the rate in "
        "force then. Zero on a skipped night. Reads unknown outside the evening and night."
    ),
    "tomorrow_outlook": (
        "What the solar day the charge plan is for should cost: grid import plus tonight's "
        "charge, less the export credit. The day is tomorrow until midnight and today from "
        "midnight to 08:00. It runs the plan's own half-hour simulation from the level tonight's "
        "charge leaves, never below the minimum SoC, and prices each half hour's import at the "
        "rate in force then, with a dated tariff change on that day. The charge is the "
        "Estimated Overnight Charge Cost figure. An estimate, not a bill. Unknown without a "
        "battery capacity. Attributes: `day`, `import_kwh`, `import_cost`, `export_kwh`, "
        "`export_credit`, `charge_kwh`, `charge_cost`, `net_cost`, `end_soc_pct`, "
        "`min_soc_pct`, `forecast_kwh`, `basis` (the forecast and load used, in words) and "
        "`table` (the figures as a markdown table)."
    ),
    "estimated_soc_at_sunrise": (
        "Projected SoC when solar starts, taken as 08:00, if no charge happens: the battery "
        "from now to sunrise on the house load, ignoring tonight's planned charge. It holds at "
        "the minimum SoC when the battery would run flat, so in the evening it can read the "
        "minimum although a charge is planned. This is the figure the Battery Overnight "
        "Outlook and Confidence sensors judge. It spreads the daily average load evenly over "
        "the hours, the flat load. While solar is generating it covers the night from the time "
        "solar is expected to stop (from the forecast's shape, or 20:00) from the current SoC. "
        "See Estimated SoC at Sunrise With the Planned Charge for the same night with the "
        "charge in it. Reads unknown outside the evening and night."
    ),
    "estimated_soc_at_sunrise_with_charge": (
        "Projected SoC at the next 08:00 with tonight's planned charge in it: the battery runs "
        "down to the start of the charge window, the window adds charge up to the target, and "
        "the battery runs down again to sunrise, never below the minimum SoC. The window is "
        "sized for the SoC the battery will have when it opens, as the plan writes it. On a "
        "skipped night, with no timed charge window, or once the window is over, it equals "
        "Estimated SoC at Sunrise Without a Charge. It does not feed Battery Overnight Outlook "
        "or Confidence. It reads the learned per-slot load profile the charge plan uses (scaled "
        "to the daily average), and falls back to the flat average until there is a usable "
        "profile. `basis` says which. Attributes: `soc_at_charge_start` (the SoC when the window "
        "opens), "
        "`charge_added_pct` (points the window adds), `charge_window` (for example `02:00 to "
        "04:35`) and `basis` (in words, what the figure assumes). Reads unknown outside the "
        "evening and night."
    ),
    "night_survival_reason": (
        "Whether the battery should last until 08:00, with any shortfall. "
        "The charge plan does not skip a night this sensor calls Critical. Reads unknown "
        "outside the evening and night."
    ),
    "night_survival_confidence": (
        "Safe, Warning (within 5 points of minimum SoC) or Critical, judged without a "
        "charge. The attributes say why and give the numbers. `outlook` and `summary` say it "
        "in words for the dashboard, for example Lasts the night, with the charge expected at "
        "sunrise. While tonight's planned charge counts, `summary` and `explanation` also "
        "give the figure with it and say whether it covers a Warning or Critical night. The "
        "level does not change. Reads unknown outside the evening and night."
    ),
    "cheap_rate_floor_status": "State of the cheap rate floor top-up, or Inactive.",
    "immersion_divert_reason": "Why the immersion is on or off.",
    "immersion_status": (
        "ok, or error when the heater switch or a temperature sensor you set is missing or "
        "unavailable, or a temperature sensor has not reported for an hour. The `cause` "
        "attribute says which, and `sources` lists each entity with its state, when it last "
        "reported and how many minutes ago. Needs the immersion switch. The red Hot water tile "
        "on the main page shows while it reads error."
    ),
    "immersion_water_temperature": (
        "Reading of the immersion temperature sensor you set. Also lets a stored dashboard "
        "show the water temperature as soon as a sensor is set. With Immersion Scheduled "
        "Heating on, the `planned_heating` attribute says in a sentence what the immersion "
        "plans for the next ready time and the cheapest window. With ready times set it also "
        "has `ready_by`, `expected_ready`, `heating_rate_c_per_h` and `heating_rate_source`."
    ),
    "immersion_lower_water_temperature": (
        "Reading of the lower immersion temperature sensor you set, for the graphs. Nothing "
        "decides from it. The Hot water chart draws it next to Water Temperature."
    ),
    "immersion_run_limit": (
        "Whether a scheduled run of the immersion was stopped by the longest immersion run: "
        "`off`, `idle` or `reached`. `reached` lasts until scheduled heating stops wanting the "
        "heater, which is when the window closes, the ready time passes or the water is warm "
        "enough. It is `off` when the longest run is 0 or the warning is turned off in the hot "
        "water settings. The Home energy dashboard shows a banner while it is `reached`."
    ),
    "water_heating_ready_by_trigger": (
        "A trigger for the start for a ready time: `idle` or `start_now`. It becomes `start_now` "
        "at the start for the ready time, the ready time less the run the water needs to reach "
        "the target. The water counts as needing heat as soon as it is 1 °C below the target, "
        "and the colder it is, the longer the run and the earlier the start. Once fired it "
        "holds until the water is at the target or the ready time has passed. It needs a ready "
        "time and the immersion schedule. It sends no alert and never switches anything: build "
        "the alert on a change of state, as in [Automations](automations.md). Attributes: "
        "`alt_label`, and while it is not idle `run_minutes`, `start_by`, `ready_time` and "
        "`saving_per_kwh`."
    ),
    "water_heating_low_water_trigger": (
        "A trigger that keeps the immersion from restarting: `idle` or `start_now`. It becomes "
        "`start_now` while the water is within 1 °C above the lower boundary (or below it) and "
        "the alternative is cheaper than the grid, so a run can lift the water before the "
        "immersion tops it up. The boundary is the lower of the minimum temperature plus the "
        "restart gap, and the target less the restart gap, so raising the minimum temperature "
        "makes it fire sooner. It stays idle while solar surplus is heating the water. Once fired "
        "it holds until the water is at the target or has recovered 3 °C above the lower "
        "boundary, and ends at once if the alternative stops being cheaper. It sends no alert "
        "and never switches anything. Attributes: `alt_label`, "
        "and while it is not idle `run_minutes` and `saving_per_kwh`."
    ),
    "water_heating_cheapest_source": (
        "The cheapest way to heat the water now: `electricity`, `solar` or `alternative`. "
        "Compares the cost of a kWh of heat from the grid (after discount and VAT), from solar "
        "surplus (the export rate) and from the alternative heating you set (oil, gas, a heat "
        "pump, in the unit you chose). Advice only: the integration does not control the other "
        "system. The `suggestion` attribute is a sentence saying what to do and until when, and "
        "calls the alternative by your name for it, held in `alt_label` (Oil by default). Other "
        "attributes: `alt_cost_per_kwh`, `electricity_cost_per_kwh`, "
        "`cheapest_electricity_cost_per_kwh` (to the next ready time or 24 hours), "
        "`alt_saving_per_kwh` (negative when the alternative is dearer), `best_hours_for_alt`, "
        "`horizon`, `horizon_ends` and `cheapest_source_in_horizon`. With a water temperature "
        "reading it also says whether the water needs heating. While scheduled heating is on and "
        "a ready time is set, and the alternative is cheaper than the grid the immersion plan "
        "would use, it adds `alt_start_by` (local time), `alt_run_minutes` and "
        "`alt_for_ready_time`: start it then and the immersion only tops up. Absent when no "
        "start is needed. `alt_keep_warm` is a sentence, present while the water is at or below "
        "the lower of the minimum temperature plus the restart gap and the target less the "
        "restart gap, solar surplus is not heating it and the alternative is cheaper than the "
        "grid now. The suggestion puts the start first, then the keep-warm run. "
        "After 7 days of the immersion's grid heating it also suggests a recurring schedule, "
        "apart from `suggestion`: `alt_schedule` (a list of `HH:MM to HH:MM` windows, empty when "
        "nothing is worth suggesting), `alt_schedule_saving` (saved over the record, in your "
        "currency), `alt_schedule_days` (complete days read, up to 14) and "
        "`alt_schedule_suggestion` (the sentence, only with a schedule). All four are absent "
        "before 7 days. Use them in your own automations: the integration does not switch the "
        "other system. The costs, hours, start, keep-warm and schedule attributes are not "
        "written to the history database. "
        "Unavailable while the cost cannot be read."
    ),
    "ev_charger_state": (
        "disconnected, connected, charging, paused, boosting, completed, unknown or offline "
        "(the charger is unavailable). The `sources` attribute lists the status, power and session "
        "energy entities it reads, with their state, when each last reported and how many "
        "minutes ago. "
        "Charging and boosting need the charger to be drawing power."
    ),
    "car_plug_status": (
        "plugged_in, not_plugged_in or unknown: whether a car is plugged in at home, decided from "
        "the charger and the car together. The charger wins when it says connected. Attributes: "
        "`source` (charger, car, charger_and_car or none), `confidence`, `conflict` (the two "
        "disagree) and `car_matches` (false when the charger is connected but the car is away, "
        "so it is probably another car). A car reading older than an hour is ignored."
    ),
    "car_battery_level": "The car's charge in percent, from the battery sensor you picked.",
    "car_charging_power": (
        "The charger's power while this car is plugged in at home, else 0 W. Few cars report "
        "their own charge power, so the charger's reading is used."
    ),
    "car_at_home": (
        "home, away or unknown, from the car's device tracker. Only the state is read, never "
        "the position."
    ),
    "ev_power": "EV charger power.",
    "ev_session_energy": "Energy of the current session, as reported by the charger.",
    "ev_session_cost": (
        "Cost of the current charging session, or of the last one while the car is unplugged. "
        "A session runs from plug-in to unplug and keeps counting across midnight. Each step is "
        "priced as EV Charging Cost Today prices it, so solar that reached the car costs nothing. "
        "Attributes: `session_energy_kwh`, `started`, `ended` (empty while charging), "
        "`recent_sessions` (the last 10 finished sessions, newest first) and `recent_table` "
        "(the same as a markdown table)."
    ),
    "ev_km_charged_today": "EV energy today divided by car efficiency. Empty with no EV energy.",
    "ev_cost_per_km_today": "EV cost today divided by km charged.",
    "ev_draining_battery": (
        "yes while the charger is charging, drawing power, and the battery discharges over 200 W."
    ),
    "ev_protection_reason": (
        "Reason for the latest EV charge mode decision. The `recent_commands` attribute lists the "
        "last 50 commands sent to the charger and the mode changes it made itself."
    ),
    "ev_charging_window": "The hours the car charges from the grid: your start and end times.",
    "ev_charging_plan": (
        "What the car will do and when, such as the hours it charges in. With a car set "
        "up it also says the car's charge and, with its battery size set, the energy it needs."
    ),
    "ev_charging_source": "Not charging, Solar, Grid, Battery or Mixed.",
    "ev_solar_surplus_available": "Available when net solar surplus is 1380 W or more.",
    "solar_forecast_kwh_today": (
        "The charge plan's forecast for today, blended toward the pessimistic estimate and"
        " scaled by the accuracy correction. Not the provider's figure."
    ),
    "solar_forecast_raw_today": (
        "The forecast provider's own figure for today, as it stood just before midnight."
        " Empty when none was seen then."
    ),
    "solar_actual_vs_forecast_pct": (
        "Solar generated today as a share of the provider's forecast for today"
        " (Solar forecast today (provider)). Empty without one."
    ),
    "yesterday_forecast_accuracy_pct": (
        "Yesterday's actual solar as a share of the forecast for that day."
        " A day that beats the forecast reads above 100, with no upper limit."
    ),
    "forecast_accuracy_7day_avg_pct": "Average of the last 7 daily accuracy values.",
    "carbon_intensity": "Value of the carbon intensity entity you set.",
    "carbon_intensity_status": "Low (under 200), Medium (under 400) or High, in g CO2/kWh.",
    "today_summary": "Solar, import cost, immersion savings and self-sufficiency for today.",
    "charge_plan": (
        "Tonight's target, the percentage to add and the cost, or Skip charge. Through the day "
        "it says when the plan will be ready, and after the night's charge that the charge is "
        "complete (see When the overnight plan is shown)."
    ),
    "tariff_in_use": (
        "The rates in force today in one line. The html attribute holds a strip of the day "
        "in each rate's colour and the tables."
    ),
    "week_summary": "Solar, import cost and self-sufficiency for this week.",
    "dry_run_active": (
        "True when dry run mode is on. The `summary` attribute reads On or Off, "
        "for the dashboard tile. On a test instance (see Configuration) the "
        "`test_instance` attribute is also true."
    ),
    "dry_run_last_skipped": "The last action dry run mode held back.",
    "active_repairs": (
        "How many of this integration's repairs are open and not ignored, the ones under "
        "**Settings → System → Repairs**. Attributes: `issues` (each one's `issue_id`, `title`, "
        "`severity` and `fixable`) and `summary` (one bold line per repair and a link to the "
        "Repairs page, for a dashboard markdown card, empty while there are none)."
    ),
    "charge_target_conflict": (
        "none, or suspected when something other than this integration seems to be setting the "
        "charge target: at least 2 changes to it in the last 3 days that this integration did "
        "not send and no Home Assistant user made. The `changes`, `last_seen` and `target_entity` "
        "attributes say how many, when the newest was, and which entity. Common causes are "
        "GivTCP's SmartTarget, Predbat and the app. The dashboard shows a banner while the "
        "state is suspected. It clears after 3 days without a change."
    ),
    "setup_progress": (
        "complete once the required setup is done, incomplete before that. The `items` "
        "attribute lists each step with whether it is done and whether it is required. "
        "The dashboard shows a checklist while the state is incomplete."
    ),
    "integration_version": "Installed integration version.",
}


# What a sensor needs in order to exist, from `requires=` in its description.
REQUIRES_NOTES: dict[str, str] = {
    "EV_CHARGER": "Created only with an EV charger.",
    "CAR": "Created only with a car set up in the options.",
    "IMMERSION_SWITCH": "Created only with an immersion switch.",
    "IMMERSION_SENSOR": "Created only with an immersion temperature sensor.",
    "IMMERSION_LOWER_SENSOR": "Created only with a lower immersion temperature sensor.",
    "IMMERSION_THERMOSTAT": "Created only with an immersion switch and temperature sensor.",
    "ALTERNATIVE_HEAT": (
        "Created only with alternative water heating on, a cost set and an immersion switch."
    ),
}

RETIRED_SENSORS: tuple[tuple[str, str], ...] = (
    ("pre_boost_export_recommended", "Pre-boost export recommended"),
    ("pre_boost_export_kwh", "Pre-boost exportable kWh"),
    ("pre_boost_export_net_gain", "Pre-boost export net gain"),
)
# (key, name before, name now). The key and the entity ID of an existing install do not change.
RENAMED_SENSORS: tuple[tuple[str, str, str], ...] = (
    ("import_kwh_peak_today", "Import at peak rate", "Import at base rate"),
    ("import_kwh_peak_yesterday", "Import at peak rate yesterday", "Import at base rate yesterday"),
    ("import_kwh_peak_this_week", "Import at peak rate this week", "Import at base rate this week"),
    (
        "import_kwh_peak_this_month",
        "Import at peak rate this month",
        "Import at base rate this month",
    ),
    ("import_cost_peak_today", "Import cost at peak rate", "Import cost at base rate"),
    ("peak_import_fraction_today", "Peak rate import fraction", "Base rate import fraction"),
    ("night_survival_reason", "Battery Night Survival Status", "Battery Overnight Outlook"),
    ("night_survival_confidence", "Night Survival Confidence", "Battery Overnight Confidence"),
    (
        "estimated_soc_at_sunrise",
        "Estimated SoC at Sunrise",
        "Estimated SoC at Sunrise Without a Charge",
    ),
    (
        "immersion_savings_yesterday",
        "Immersion savings yesterday",
        "Solar savings yesterday",
    ),
    (
        "immersion_savings_this_week",
        "Immersion savings this week",
        "Solar savings this week",
    ),
    (
        "immersion_savings_this_month",
        "Immersion savings this month",
        "Solar savings this month",
    ),
)
RENAMED_NOTE = (
    "The base rate sensors were renamed because they measure the base rate, the rate that "
    "applies while no timed rate period is active. They are not a peak band, and no peak band "
    "is configured. The two overnight sensors were renamed because night survival read like "
    "an alarm: they tell whether the battery lasts the night. The sunrise estimate was renamed "
    "because it leaves tonight's planned charge out, and a second sensor now gives the "
    "figure with the charge. The immersion savings sensors were renamed because they count "
    "diverted solar energy only, not what the heater draws from the grid, which the "
    "Immersion Cost sensors show. They sit on the Immersion device, so their full names still "
    "start with Immersion. In every group the key and the unique ID did not change, so "
    "history, statistics and automations carry on. An install made before a rename keeps its "
    "old entity IDs, which still contain `peak`, `night_survival`, `immersion_savings` or the "
    "plain `estimated_soc_at_sunrise`. A new install builds entity IDs from the new names."
)
RETIRED_NOTE = (
    "These sensors were removed. The integration never writes or advises forced battery "
    "export, and the gain figure was wrong. Setup deletes their entries from the entity "
    "registry. A dashboard card or automation that still uses one shows `unavailable` or "
    "`unknown` until you remove the reference."
)


def _attr(node: ast.expr | None) -> str:
    """Return the last name of a Name or Attribute node, or the constant's text."""
    if node is None:
        return ""
    if isinstance(node, ast.Attribute):
        return node.attr
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Constant):
        return "" if node.value is None else str(node.value)
    return ast.unparse(node)


def _literal(node: ast.expr | None, default):
    """Return a literal value from the node, or *default* when the node is absent."""
    if node is None:
        return default
    return ast.literal_eval(node)


def description_files() -> list[Path]:
    """Return the theme modules in the order sensor_descriptions/__init__.py joins them."""
    tree = ast.parse((DESCRIPTIONS_DIR / "__init__.py").read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.AnnAssign) and getattr(node.target, "id", "") == TABLE_NAME:
            return [DESCRIPTIONS_DIR / f"{part.value.value.id}.py" for part in node.value.elts]
    raise SystemExit(f"{TABLE_NAME} not found in sensor_descriptions/__init__.py")


def _description_calls(path: Path) -> list[ast.Call]:
    """Return the description constructor calls of one module, in source order."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    calls = [
        n
        for n in ast.walk(tree)
        if isinstance(n, ast.Call) and getattr(n.func, "id", "") == DESCRIPTION_CLASS
    ]
    return sorted(calls, key=lambda n: n.lineno)


def load_sensors() -> list[dict]:
    """Read every sensor description from sensor_descriptions/, in table order."""
    names = json.loads(EN_JSON.read_text(encoding="utf-8"))["entity"]["sensor"]
    calls = [call for path in description_files() for call in _description_calls(path)]
    sensors = []
    for call in calls:
        kw = {k.arg: k.value for k in call.keywords}
        key = ast.literal_eval(kw["key"])
        tkey = _literal(kw.get("translation_key"), key)
        name = names.get(tkey, {}).get("name") or _literal(kw.get("name"), key)
        unit_node = kw.get("native_unit_of_measurement")
        unit = UNITS.get(_attr(unit_node), _attr(unit_node))
        state_class = _attr(kw.get("state_class")).lower() or "none"
        reset_period = _literal(kw.get("reset_period"), None) or (
            "day" if _literal(kw.get("is_daily_total"), False) else None
        )
        available_fn = kw.get("available_fn")
        sensors.append(
            {
                "key": key,
                "name": name,
                "unit": unit,
                "device_class": _attr(kw.get("device_class")).lower(),
                "state_class": state_class,
                "enabled": bool(_literal(kw.get("entity_registry_enabled_default"), True)),
                "last_reset": reset_period if state_class == "total" else None,
                "diagnostic": _attr(kw.get("entity_category")) == "DIAGNOSTIC",
                "requires": _attr(kw.get("requires")),
                "needs_ev": (
                    available_fn is not None and "ev_available" in ast.unparse(available_fn)
                ),
            }
        )
    return sensors


def group_of(key: str) -> str:
    """Return the group heading for a sensor key."""
    if key in KEY_GROUPS:
        return KEY_GROUPS[key]
    for suffix, group in SUFFIX_GROUPS:
        if key.endswith(suffix):
            return group
    return "Other"


def _cell(value: str) -> str:
    return value if value else "-"


def _row(sensor: dict) -> str:
    notes = []
    if sensor["requires"]:
        notes.append(REQUIRES_NOTES[sensor["requires"]])
    if sensor["needs_ev"]:
        notes.append("EV charger needed.")
    if sensor["diagnostic"]:
        notes.append("Diagnostic category.")
    text = " ".join([DESCRIPTIONS.get(sensor["key"], ""), *notes]).strip()
    cells = [
        sensor["name"],
        f"`{sensor['key']}`",
        _cell(sensor["unit"]),
        _cell(sensor["device_class"]),
        sensor["state_class"],
        sensor["last_reset"] or "no",
        "yes" if sensor["enabled"] else "no",
        _cell(text),
    ]
    return "| " + " | ".join(cells) + " |"


def _renamed_section() -> list[str]:
    """The table of sensors whose display name changed."""
    rows = [f"| `{key}` | {old} | {new} |" for key, old, new in RENAMED_SENSORS]
    return [
        "## Renamed sensors",
        "",
        RENAMED_NOTE,
        "",
        "| Key | Previous name | Name now |",
        "|---|---|---|",
        *rows,
        "",
    ]


def _retired_section() -> list[str]:
    """The table of sensors the integration no longer creates."""
    rows = [f"| {name} | `{key}` |" for key, name in RETIRED_SENSORS]
    return ["## Removed sensors", "", RETIRED_NOTE, "", "| Sensor | Key |", "|---|---|", *rows, ""]


def generate() -> str:
    """Return the full text of docs/sensors.md."""
    sensors = load_sensors()
    enabled = sum(1 for s in sensors if s["enabled"])
    by_group: dict[str, list[dict]] = {g: [] for g in GROUPS}
    for sensor in sensors:
        by_group[group_of(sensor["key"])].append(sensor)

    lines = [
        "<!-- Generated by scripts/gen_sensor_docs.py from sensor.py. Do not edit by hand. -->",
        "",
        "# Sensors",
        "",
        f"The integration creates {len(sensors)} sensors. {enabled} are enabled by default and "
        f"{len(sensors) - enabled} are disabled. Enable a disabled sensor in "
        "**Settings > Devices & Services > GivEnergy Inverter Manager > entities**.",
        "",
        "This page is generated from the code. Run `python scripts/gen_sensor_docs.py` after "
        "changing `sensor.py`. For switches and numbers, see "
        "[Entities](entities.md).",
        "",
        "Column guide:",
        "",
        "- **Key**: the suffix of the sensor's unique ID. It does not set the entity ID. "
        "Home Assistant builds the entity ID from the device name and the sensor name, for "
        "example `sensor.givenergy_inverter_manager_solar_power`. Check yours in "
        "**Settings > Entities**.",
        "- **Unit**: `currency` is the symbol of the currency chosen in the tariff.",
        "- **Last reset**: `day`, `week`, `month` or `year` means the sensor reports "
        "`last_reset` as the start of that period. `no` means it reports none. See "
        "[Long-term statistics](long-term-statistics.md).",
        "- **Enabled**: whether the sensor is enabled when first created.",
        "",
        "Home Assistant keeps a state of at most 255 characters. A sensor whose state is a "
        "sentence cuts a longer one at the end of a sentence or clause and ends it with `…`. "
        "While it is cut, the sensor carries the whole text in its `full_text` attribute. The "
        "attribute is absent when the text fits, and it is kept out of the recorder.",
        "",
        "A sensor marked `Created only with ...` exists only while that device is present: an "
        "EV charger the integration discovered, the immersion switch, or the immersion "
        "temperature sensor. An install without the device has no such sensor, so nothing "
        "sits unavailable. The sensor appears by itself when the device appears: when "
        "discovery first finds an EV charger, or after an options change that sets the "
        "immersion entities (the entry reloads). The registry entries of a device that is "
        "gone are removed when the entry next loads. An EV charger's are kept while Home "
        "Assistant is starting, because its own integration may not have loaded yet. A "
        "dashboard made by the integration follows these changes. See "
        "[Dashboard](dashboard.md#devices-you-add-or-remove-later).",
        "",
    ]
    for group, members in by_group.items():
        if not members:
            continue
        lines += [f"## {group}", ""]
        if GROUPS[group]:
            lines += [GROUPS[group], ""]
        lines += [
            "| Sensor | Key | Unit | Device class | State class | Last reset | Enabled | "
            "What it reports |",
            "|---|---|---|---|---|---|---|---|",
        ]
        lines += [_row(s) for s in members]
        lines.append("")
    lines += _renamed_section()
    lines += _retired_section()
    return "\n".join(lines).rstrip("\n") + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="fail if docs/sensors.md is stale")
    parser.add_argument("--stdout", action="store_true", help="print the page instead of writing")
    args = parser.parse_args(argv)

    text = generate()
    if args.stdout:
        sys.stdout.write(text)
        return 0
    if args.check:
        current = OUTPUT.read_text(encoding="utf-8") if OUTPUT.exists() else ""
        if current != text:
            sys.stderr.write("docs/sensors.md is out of date. Run scripts/gen_sensor_docs.py\n")
            return 1
        return 0
    OUTPUT.write_text(text, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
