"""What the notification says when the store corrects the followed tariff, and when it prices anew."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from custom_components.givenergy_inverter_manager import tariff_updater
from custom_components.givenergy_inverter_manager.core.tariff_update import Outcome, UpdateDecision

RECORD = {"provider_name": "P Energy", "name": "Plan", "effective_from": "2026-01-01"}


def _announce(*, corrected: bool) -> str:
    persistent = MagicMock()
    entry = SimpleNamespace(entry_id="abc")
    with patch.dict(
        "sys.modules", {"homeassistant.components.persistent_notification": persistent}
    ), patch("homeassistant.components.persistent_notification", persistent, create=True):
        decision = UpdateDecision(Outcome.APPLY, record=RECORD, corrected=corrected)
        tariff_updater._announce_update(MagicMock(), entry, decision)  # type: ignore[arg-type]
    return str(persistent.async_create.call_args.args[1])


def test_a_correction_says_the_prices_were_corrected_and_that_counted_costs_keep_theirs() -> None:
    text = _announce(corrected=True)

    assert "corrected the prices of P Energy Plan from 2026-01-01" in text
    assert "Costs already counted keep" in text


def test_a_new_revision_says_it_has_new_prices() -> None:
    text = _announce(corrected=False)

    assert text == "P Energy Plan has new prices from 2026-01-01. Your saved rates now use them."


@pytest.mark.parametrize("corrected", [True, False])
def test_both_texts_name_the_tariff_and_the_day(corrected: bool) -> None:
    text = _announce(corrected=corrected)

    assert "P Energy Plan" in text and "2026-01-01" in text
