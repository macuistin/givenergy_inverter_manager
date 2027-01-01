"""What a newer revision of a followed store tariff does to the saved options."""

from __future__ import annotations

from datetime import date, time

from utility_tariffs_lib.tariff import (
    Locale,
    TariffConfig,
    definition_from_config,
)
from utility_tariffs_lib.tariff.periods import RatePeriod

from custom_components.givenergy_inverter_manager.core.tariff_update import (
    NOT_LISTED,
    Outcome,
    ended,
    undo,
)
from custom_components.givenergy_inverter_manager.core.tariff_update import decide as _decide
from custom_components.givenergy_inverter_manager.core.tariff_update import moved as _moved
from custom_components.givenergy_inverter_manager.core.wizard_store import (
    StorePlan,
    choose_tariff,
    source_options,
    source_record,
)


def _plan(definition):  # noqa: ANN001, ANN202
    return StorePlan({}, definition, definition.effective_from)


def decide(record, definition, options, bill_start_day):  # noqa: ANN001, ANN202
    return _decide(record, _plan(definition), options, bill_start_day)


def moved(record, picked, definition, options, bill_start_day):  # noqa: ANN001, ANN202, PLR0913
    return _moved(record, picked, _plan(definition), options, bill_start_day)


PICKED = {"country": "IE", "provider": "acme", "tariff": "home", "area": "all"}


def _definition(effective: date, **changes: object):  # noqa: ANN202
    values = {
        "rate_periods": [RatePeriod("Night", 0.18, time(23), time(8))],
        "base_rate": 0.365,
        "base_rate_name": "Day",
        "export_rate": 0.195,
        "standing_charge": 0.8259,
        "pso_levy": 1.46,
        "vat_rate": 9.0,
        "discount_rate": 0.0,
        "bill_start_day": 1,
    }
    values.update(changes)
    return definition_from_config(
        TariffConfig(**values),  # type: ignore[arg-type]
        Locale("EUR", "IE", "Europe/Dublin", effective),
    )


def _saved(auto_update: bool = True):  # noqa: ANN202
    first = _definition(date(2026, 1, 1))
    record = {**source_record(PICKED, first), "auto_update": auto_update}
    return record, source_options(record, choose_tariff(first, 1))


def test_the_same_or_an_older_revision_changes_nothing() -> None:
    record, options = _saved()
    assert decide(record, _definition(date(2026, 1, 1)), options, 1).outcome is Outcome.CURRENT


def test_a_hand_edited_tariff_is_never_touched() -> None:
    record, options = _saved()
    edited = {**record, "kind": "based_on"}
    assert decide(edited, _definition(date(2026, 6, 1)), options, 1).outcome is Outcome.CURRENT
    assert decide(None, _definition(date(2026, 6, 1)), options, 1).outcome is Outcome.CURRENT


def test_a_newer_revision_applies_whole_and_keeps_the_old_one_for_undo() -> None:
    record, options = _saved()
    newer = _definition(date(2026, 6, 1), base_rate=0.4, standing_charge=0.9)
    decision = decide(record, newer, options, 1)
    assert decision.outcome is Outcome.APPLY
    assert decision.options["base_rate"] == 0.4
    assert decision.options["standing_charge_per_day"] == 0.9
    assert decision.record["effective_from"] == "2026-06-01"
    restored = undo(decision.record)
    assert restored is not None
    assert restored["base_rate"] == 0.365
    assert restored["tariff_source"]["effective_from"] == "2026-01-01"
    assert restored["tariff_source"]["auto_update"] is False
    assert "previous" not in restored["tariff_source"]


def test_with_updates_off_a_newer_revision_is_only_offered() -> None:
    record, options = _saved(auto_update=False)
    decision = decide(record, _definition(date(2026, 6, 1), base_rate=0.4), options, 1)
    assert decision.outcome is Outcome.OFFER
    assert decision.options == {}


def test_a_revision_that_cannot_be_priced_needs_attention() -> None:
    record, options = _saved()
    many = [RatePeriod(f"R{hour}", 0.1 + hour / 100, time(hour), time(hour + 1)) for hour in range(6)]
    decision = decide(record, _definition(date(2026, 6, 1), rate_periods=many), options, 1)
    assert decision.outcome is Outcome.ATTENTION
    assert decision.reasons


def test_an_ended_tariff_needs_attention_but_a_hand_edited_one_does_not() -> None:
    record, _ = _saved()
    assert ended(record).reasons == [NOT_LISTED]
    assert ended({**record, "kind": "based_on"}).outcome is Outcome.CURRENT


def test_undo_with_nothing_to_undo_is_none() -> None:
    record, _ = _saved()
    assert undo(record) is None


def test_a_typed_export_rate_survives_a_new_revision_with_no_export_price() -> None:
    first = _definition(date(2026, 1, 1), export_rate=0.0)
    record = {**source_record(PICKED, first, 0.195), "auto_update": True}
    options = source_options(record, choose_tariff(first, 1, 0.195))
    newer = _definition(date(2026, 6, 1), export_rate=0.0, base_rate=0.4)
    decision = decide(record, newer, options, 1)
    assert decision.outcome is Outcome.APPLY
    assert decision.options["export_rate"] == 0.195
    assert decision.record["export_rate"] == 0.195


def test_a_typed_export_rate_gives_way_to_a_price_the_store_now_holds() -> None:
    first = _definition(date(2026, 1, 1), export_rate=0.0)
    record = {**source_record(PICKED, first, 0.195), "auto_update": True}
    options = source_options(record, choose_tariff(first, 1, 0.195))
    newer = _definition(date(2026, 6, 1), export_rate=0.21)
    decision = decide(record, newer, options, 1)
    assert decision.options["export_rate"] == 0.21
    assert "export_rate" not in decision.record


def _revised(definition, number: int):  # noqa: ANN001, ANN202
    from dataclasses import replace

    return replace(definition, revision=number)


def test_a_correction_with_the_same_start_day_is_applied() -> None:
    record, options = _saved()
    corrected = _revised(_definition(date(2026, 1, 1), base_rate=0.30), 2)

    decision = decide(record, corrected, options, 1)

    assert decision.outcome is Outcome.APPLY
    assert decision.corrected
    assert decision.options["base_rate"] == 0.30
    assert decision.record["revision"] == 2


def test_a_correction_is_only_offered_when_updates_are_off() -> None:
    record, options = _saved(auto_update=False)
    corrected = _revised(_definition(date(2026, 1, 1), base_rate=0.30), 2)

    decision = decide(record, corrected, options, 1)

    assert decision.outcome is Outcome.OFFER
    assert decision.corrected


def test_a_record_without_a_revision_number_is_never_a_correction() -> None:
    record, options = _saved()
    del record["revision"]
    corrected = _revised(_definition(date(2026, 1, 1), base_rate=0.30), 2)

    assert decide(record, corrected, options, 1).outcome is Outcome.CURRENT


def test_the_same_revision_is_not_a_correction() -> None:
    record, options = _saved()

    assert decide(record, _revised(_definition(date(2026, 1, 1)), 1), options, 1).outcome is (
        Outcome.CURRENT
    )


def test_an_ended_plan_moves_to_the_plan_that_took_over_and_undo_puts_it_back() -> None:
    record, options = _saved()
    picked = {"provider": "acme", "tariff": "home-2027", "area": "all"}
    successor = _definition(date(2027, 1, 1), base_rate=0.4)

    decision = moved(record, picked, successor, options, 1)

    assert decision.outcome is Outcome.APPLY
    assert decision.options["base_rate"] == 0.4
    assert decision.record["tariff"] == "home-2027"
    assert decision.record["effective_from"] == "2027-01-01"
    assert decision.replaced == "Household Tariff from the saved options"
    back = undo(decision.record)
    assert back is not None
    assert back["base_rate"] == 0.365
    assert back["tariff_source"]["tariff"] == "home"


def test_with_updates_off_the_move_is_only_offered() -> None:
    record, options = _saved(auto_update=False)
    picked = {"provider": "acme", "tariff": "home-2027", "area": "all"}

    decision = moved(record, picked, _definition(date(2027, 1, 1)), options, 1)

    assert decision.outcome is Outcome.OFFER
    assert decision.options == {}
