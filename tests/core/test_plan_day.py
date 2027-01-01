"""A store plan the rate options cannot hold is kept whole and priced one day at a time."""

from __future__ import annotations

import copy
from datetime import date
from decimal import Decimal
from typing import Any

import pytest
from utility_tariffs_lib.tariff import BillInputs, parse_definition, price_bill

from custom_components.givenergy_inverter_manager.core.plan_day import (
    day_options,
    day_view_reason,
    plan_applies,
)
from custom_components.givenergy_inverter_manager.core.tariff import (
    options_after_tariff_save,
    tariff_in_force,
)
from custom_components.givenergy_inverter_manager.core.tariff_config import build_tariff
from custom_components.givenergy_inverter_manager.core.tariff_update import Outcome, decide, undo
from custom_components.givenergy_inverter_manager.core.wizard_changes import describe_changes
from custom_components.givenergy_inverter_manager.core.wizard_store import (
    StorePlan,
    choose_plan,
    review_text,
    source_options,
    source_record,
)
from custom_components.givenergy_inverter_manager.core.wizard_tariff import TariffSubmission
from tests.core.test_tariff_source import _document

FRIDAY = date(2026, 1, 2)
SATURDAY = date(2026, 1, 3)
PICKED = {"country": "IE", "provider": "p", "tariff": "t", "area": "all"}


def _weekend_plan(**changes: Any) -> dict[str, Any]:
    """Night every day, and a cheap afternoon on Saturdays and Sundays."""
    document = _document(**changes)
    document["import"] = {
        "base": {"name": "Day", "price": "0.30"},
        "zones": [
            {"name": "Night", "priority": 1, "price": "0.15", "hours": "23:00-08:00"},
            {
                "name": "Weekend", "priority": 2, "price": "0.10", "hours": "12:00-16:00",
                "days": ["sat", "sun"],
            },
        ],
    }
    return document


def _plan(document: dict[str, Any], on: date = FRIDAY) -> StorePlan:
    return StorePlan(document, parse_definition(document), on)


def _flat_plan(**changes: Any) -> dict[str, Any]:
    """The same tariff with no weekend rate, which the options can hold."""
    return _document(export={"base": {"name": "Export", "price": "0"}}, **changes)


def _saved(document: dict[str, Any] | None = None) -> dict[str, Any]:
    plan = _plan(document or _weekend_plan())
    record = source_record(PICKED, plan.definition)
    return source_options(record, choose_plan(plan, 1))


def test_a_plan_the_options_hold_is_not_kept_whole() -> None:
    choice = choose_plan(_plan(_flat_plan()), 1)
    assert choice.usable
    assert "tariff_plan" not in choice.options


def test_a_weekend_plan_is_kept_and_priced_with_tax_for_each_day() -> None:
    options = _saved()
    friday = tariff_in_force(options, FRIDAY)
    saturday = tariff_in_force(options, SATURDAY)

    assert friday["rate_periods"] == [
        {"name": "Night", "rate": 0.1635, "start": "23:00", "end": "08:00"}
    ]
    assert [(row["name"], row["start"]) for row in saturday["rate_periods"]] == [
        ("Weekend", "12:00"),
        ("Night", "23:00"),
    ]
    assert friday["base_rate"] == 0.327
    assert friday["vat_rate"] == 0.0
    assert friday["standing_charge_per_day"] == pytest.approx(0.8259 * 1.09, abs=0.001)


def test_a_day_of_use_costs_what_the_plan_charges() -> None:
    options = _saved()
    tariff = build_tariff(tariff_in_force(options, FRIDAY))
    energy = 10 * tariff.base_rate + 20 * tariff.rate_periods[0].rate
    ours = tariff.calculate_bill(energy, 30, 30).total
    usage = {"Day": Decimal(10), "Night": Decimal(20), "Weekend": Decimal(0)}
    theirs = price_bill(parse_definition(_weekend_plan()), BillInputs(30, 30, usage, Decimal(0))).total

    assert abs(Decimal(str(ours)) - theirs) <= Decimal("0.02")


def test_a_hand_edit_takes_over_from_the_plan() -> None:
    options = _saved()
    edited = {**options, "base_rate": 0.5}

    assert plan_applies(options)
    assert not plan_applies(edited)
    assert tariff_in_force(edited, SATURDAY) is edited


def test_editing_one_figure_starts_from_todays_prices() -> None:
    options = _saved()
    today = tariff_in_force(options, SATURDAY)
    saved = options_after_tariff_save(
        options, today, TariffSubmission({"base_rate": 0.4}, None, False), SATURDAY
    )

    assert saved["base_rate"] == 0.4
    assert saved["rate_periods"] == today["rate_periods"]
    assert not plan_applies(saved)


def test_a_new_revision_is_kept_the_same_way_and_undo_returns_the_old_plan() -> None:
    options = _saved()
    record = options["tariff_source"]
    newer = _plan(_weekend_plan(revision=2, supersedes=1, effective_from="2026-06-01"), date(2026, 6, 1))

    decision = decide(record, newer, options, 1)
    assert decision.outcome is Outcome.APPLY
    assert decision.options["tariff_plan"]["document"]["revision"] == 2
    restored = undo(decision.record)
    assert restored is not None
    assert restored["tariff_plan"] == options["tariff_plan"]


def test_a_new_revision_the_options_hold_drops_the_kept_plan() -> None:
    options = _saved()
    newer = _plan(_flat_plan(revision=2, supersedes=1, effective_from="2026-06-01"), date(2026, 6, 1))

    decision = decide(options["tariff_source"], newer, options, 1)

    assert decision.options["tariff_plan"] is None


def test_the_review_says_the_prices_are_todays() -> None:
    plan = _plan(_weekend_plan())
    assert "worked out again each day" in review_text(plan.definition, choose_plan(plan, 1))


def test_a_plan_with_holiday_rates_is_refused() -> None:
    document = copy.deepcopy(_weekend_plan())
    document["import"]["zones"][1]["holidays"] = "weekend"

    assert day_view_reason(parse_definition(document)) == "it has public holiday rates"
    assert not choose_plan(_plan(document), 1).usable


def test_the_export_price_is_left_alone_when_the_plan_pays_none() -> None:
    document = _weekend_plan()
    document["export"] = {"base": {"name": "Export", "price": "0"}}

    assert "export_rate" not in day_options(parse_definition(document), FRIDAY)


def _banded_tiers() -> dict[str, Any]:
    document = _weekend_plan()
    document["bill"]["total"]["of"]["of"]["energy"] = {
        "kind": "tiered_energy",
        "blocks": {
            "first": {"from_kwh": "0", "upto_kwh": "100", "price": "0.2"},
            "rest": {"from_kwh": "100", "price": "0.3"},
        },
    }
    return document


def _event_rates() -> dict[str, Any]:
    document = _weekend_plan()
    document["import"]["zones"][1]["events"] = "peak-days"
    return document


def _export_by_time() -> dict[str, Any]:
    document = _weekend_plan()
    document["export"]["zones"] = [
        {"name": "Evening", "priority": 1, "price": "0.3", "hours": "17:00-19:00"}
    ]
    document["bill"]["total"] = {
        "kind": "sum",
        "of": {"rest": document["bill"]["total"], "export": {"kind": "export_credit"}},
    }
    return document


@pytest.mark.parametrize(
    ("document", "reason"),
    [
        (_banded_tiers(), "the price depends on how much you have used"),
        (_event_rates(), "its rates follow announced events or the month of the bill"),
        (_export_by_time(), "the export price changes by time of day"),
    ],
)
def test_a_plan_that_cannot_be_priced_by_day_says_why(
    document: dict[str, Any], reason: str
) -> None:
    assert day_view_reason(parse_definition(document)) == reason


def test_the_change_list_says_only_that_a_plan_is_kept() -> None:
    lines = describe_changes({}, {"tariff_plan": _saved()["tariff_plan"]})

    assert lines == ["Tariff plan priced by day: no to yes"]
