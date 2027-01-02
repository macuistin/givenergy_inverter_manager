"""Shadow tariffs in Configure: add, remove, the limit, and what saving does."""

from __future__ import annotations

import pytest
from conftest import MIDDAY
from homeassistant.config_entries import ConfigEntryState
from homeassistant.data_entry_flow import FlowResultType
from wizard_support import choose, payload

from custom_components.givenergy_inverter_manager.const import CONF_SHADOW_TARIFFS


@pytest.fixture
def scenario():
    return MIDDAY


def manager(hass):
    return hass.config_entries.options


async def open_shadow_menu(hass, entry):
    result = await manager(hass).async_init(entry.entry_id)
    return await choose(manager(hass), result, "shadow_menu")


async def add_tariff(hass, result, name, **fields):
    result = await choose(manager(hass), result, "shadow_add")
    assert result["step_id"] == "shadow_add"
    return await manager(hass).async_configure(
        result["flow_id"], user_input=payload(result, shadow_name=name, rate_count="0", **fields)
    )


async def save(hass, result):
    """Back to the main menu from the shadow tariffs menu, then Save changes."""
    result = await choose(manager(hass), result, "init")
    result = await choose(manager(hass), result, "confirm")
    result = await manager(hass).async_configure(result["flow_id"], user_input={})
    # Saving reloads the entry in the background. Wait for it, or the reload can still be
    # running at teardown and leave coordinator timers behind, which fails the test.
    await hass.async_block_till_done()
    return result


async def test_a_shadow_tariff_is_added_and_saved_in_the_options(hass, loaded_entry):
    result = await open_shadow_menu(hass, loaded_entry)
    assert result["menu_options"] == ["shadow_from_list", "shadow_add", "shadow_search", "init"]

    result = await add_tariff(hass, result, "Flat", base_rate=0.25)
    assert result["step_id"] == "shadow_menu"
    assert result["menu_options"] == ["shadow_from_list", "shadow_add", "shadow_search", "shadow_remove", "init"]
    assert result["description_placeholders"]["shadow_list"] == "1 of 3: Flat"

    result = await save(hass, result)

    assert result["type"] is FlowResultType.CREATE_ENTRY
    saved = loaded_entry.options[CONF_SHADOW_TARIFFS]
    assert [(t["name"], t["base_rate"]) for t in saved] == [("Flat", 0.25)]
    await hass.async_block_till_done()
    assert loaded_entry.state is ConfigEntryState.LOADED


async def test_a_shadow_tariff_with_timed_rates_asks_for_the_rows(hass, loaded_entry):
    result = await open_shadow_menu(hass, loaded_entry)
    result = await choose(manager(hass), result, "shadow_add")
    result = await manager(hass).async_configure(
        result["flow_id"], user_input=payload(result, shadow_name="Night saver", rate_count="1")
    )
    assert result["step_id"] == "shadow_rates"

    result = await manager(hass).async_configure(
        result["flow_id"],
        user_input={
            "rate_period_1": {"name": "Boost", "rate": 0.1, "start": "02:00:00", "end": "04:00:00"}
        },
    )
    assert result["step_id"] == "shadow_menu"
    result = await save(hass, result)

    saved = loaded_entry.options[CONF_SHADOW_TARIFFS][0]
    assert saved["rate_periods"] == [
        {"name": "Boost", "rate": 0.1, "start": "02:00", "end": "04:00"}
    ]


async def test_a_name_in_use_is_refused(hass, loaded_entry):
    result = await open_shadow_menu(hass, loaded_entry)
    result = await add_tariff(hass, result, "Flat")
    result = await choose(manager(hass), result, "shadow_add")
    result = await manager(hass).async_configure(
        result["flow_id"], user_input=payload(result, shadow_name="flat", rate_count="0")
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "shadow_name_duplicate"}


async def test_the_menu_stops_offering_add_at_the_limit(hass, loaded_entry):
    result = await open_shadow_menu(hass, loaded_entry)
    for name in ("A", "B", "C"):
        result = await add_tariff(hass, result, name)
    assert result["menu_options"] == ["shadow_search", "shadow_remove", "init"]


async def test_a_shadow_tariff_is_removed(hass, loaded_entry):
    result = await open_shadow_menu(hass, loaded_entry)
    result = await add_tariff(hass, result, "A")
    result = await add_tariff(hass, result, "B")
    result = await choose(manager(hass), result, "shadow_remove")
    result = await manager(hass).async_configure(
        result["flow_id"], user_input={"shadow_remove": "A"}
    )
    assert result["description_placeholders"]["shadow_list"] == "1 of 3: B"
    result = await save(hass, result)
    assert [t["name"] for t in loaded_entry.options[CONF_SHADOW_TARIFFS]] == ["B"]


async def test_nothing_is_written_when_the_list_is_unchanged(hass, loaded_entry):
    result = await open_shadow_menu(hass, loaded_entry)
    result = await add_tariff(hass, result, "A")
    result = await choose(manager(hass), result, "shadow_remove")
    result = await manager(hass).async_configure(
        result["flow_id"], user_input={"shadow_remove": "A"}
    )
    result = await manager(hass).async_configure(
        result["flow_id"], user_input={"next_step_id": "init"}
    )
    assert "confirm" not in result["menu_options"]


async def test_a_shadow_tariff_is_chosen_from_the_store_lists(
    hass, loaded_entry, monkeypatch, tmp_path
):
    from utility_tariffs_lib.tariffstore import (
        AsyncFolderCache,
        AsyncStore,
        folder_reader,
    )
    from wizard_support import submit

    from custom_components.givenergy_inverter_manager.tariff_store import TariffStoreAccess
    from custom_components.givenergy_inverter_manager.wizard import store_steps
    from tests.support.building import build_store
    from tests.support.store_fixtures import async_reader, tariff, write_store

    folder = write_store(tmp_path, {"p/plan/1.json": tariff(effective_from="2026-01-01")})
    build_store(folder)
    store = AsyncStore(async_reader(folder_reader(folder)), AsyncFolderCache(tmp_path / "cache"))
    monkeypatch.setattr(
        store_steps, "TariffStoreAccess", lambda _hass: TariffStoreAccess(hass, store)
    )

    result = await open_shadow_menu(hass, loaded_entry)
    result = await choose(manager(hass), result, "shadow_from_list")
    assert result["step_id"] == "store_country"
    for pick in ({"country": "IE"}, {"provider": "p"}, {"tariff": "plan"}, {"area": "rural"}):
        result = await submit(manager(hass), result, **pick)
    assert result["step_id"] == "store_review"
    assert "bill_start_day" not in [str(key) for key in result["data_schema"].schema]
    assert result["description_placeholders"]["lead"].startswith("This tariff will be added")
    result = await submit(manager(hass), result, export_rate=0.1)

    assert result["step_id"] == "shadow_menu"
    assert result["description_placeholders"]["shadow_list"] == "1 of 3: P Energy Plan (Rural)"
    result = await save(hass, result)
    saved = loaded_entry.options[CONF_SHADOW_TARIFFS][0]
    assert saved["base_rate"] == 0.32
    assert saved["export_rate"] == 0.1
    assert saved["vat_included"] is True
    assert saved["source"]["area"] == "rural"
    assert "tariff_source" not in loaded_entry.options  # the active tariff is untouched


async def test_a_cheaper_plan_is_searched_for_and_added(hass, loaded_entry, monkeypatch, tmp_path):
    from utility_tariffs_lib.tariffstore import (
        AsyncFolderCache,
        AsyncStore,
        folder_reader,
    )
    from wizard_support import submit

    from custom_components.givenergy_inverter_manager.tariff_store import TariffStoreAccess
    from custom_components.givenergy_inverter_manager.wizard import shadow_search_steps
    from tests.support.building import build_store
    from tests.support.store_fixtures import async_reader, flat, write_store

    folder = write_store(tmp_path, {"p/plan/1.json": flat(start="2026-01-01")})
    build_store(folder)
    store = AsyncStore(async_reader(folder_reader(folder)), AsyncFolderCache(tmp_path / "cache"))
    monkeypatch.setattr(
        shadow_search_steps, "TariffStoreAccess", lambda _hass: TariffStoreAccess(hass, store)
    )
    # The ranking that starts with the entry reads the same store, not the internet.
    from custom_components.givenergy_inverter_manager import shadow_ranker

    monkeypatch.setattr(shadow_ranker, "TariffStoreAccess", lambda _hass: TariffStoreAccess(hass, store))
    hass.config.country = "IE"

    result = await open_shadow_menu(hass, loaded_entry)
    assert "shadow_search" in result["menu_options"]
    result = await choose(manager(hass), result, "shadow_search")
    assert result["step_id"] == "shadow_search"
    result = await submit(manager(hass), result, unit="weeks", count=4, export_rate=0.1)

    assert result["step_id"] == "shadow_search_results"
    assert "Your plan" in result["description_placeholders"]["ranking"]
    assert result["description_placeholders"]["rank_line"].startswith("Your plan")
    result = await submit(manager(hass), result, plan="p/plan/all")
    assert result["step_id"] == "shadow_menu"
    result = await save(hass, result)
    saved = loaded_entry.options[CONF_SHADOW_TARIFFS][0]
    assert saved["source"]["tariff"] == "plan"
    assert "tariff_source" not in loaded_entry.options  # the active tariff is untouched


async def _search_form(hass, loaded_entry, monkeypatch, tmp_path, files=None, **plan):
    from utility_tariffs_lib.tariffstore import (
        AsyncFolderCache,
        AsyncStore,
        folder_reader,
    )

    from custom_components.givenergy_inverter_manager.tariff_store import TariffStoreAccess
    from custom_components.givenergy_inverter_manager.wizard import shadow_search_steps
    from tests.support.building import build_store
    from tests.support.store_fixtures import async_reader, flat, write_store

    folder = write_store(tmp_path, {"p/plan/1.json": flat(start="2026-01-01", **plan)})
    build_store(folder)
    reader = async_reader(files or folder_reader(folder))
    store = AsyncStore(reader, AsyncFolderCache(tmp_path / "cache"))
    monkeypatch.setattr(
        shadow_search_steps, "TariffStoreAccess", lambda _hass: TariffStoreAccess(hass, store)
    )
    hass.config.country = "IE"
    result = await open_shadow_menu(hass, loaded_entry)
    return await choose(manager(hass), result, "shadow_search")


async def test_a_search_window_out_of_range_is_refused(hass, loaded_entry, monkeypatch, tmp_path):
    from wizard_support import submit_raw

    result = await _search_form(hass, loaded_entry, monkeypatch, tmp_path)
    result = await submit_raw(
        manager(hass), result, unit="bills", count=30, export_rate=0.1
    )
    assert result["errors"] == {"base": "search_window"}


async def test_a_search_with_no_country_is_refused(hass, loaded_entry, monkeypatch, tmp_path):
    from wizard_support import submit

    result = await _search_form(hass, loaded_entry, monkeypatch, tmp_path)
    hass.config.country = None
    result = await submit(manager(hass), result, unit="weeks", count=2, export_rate=0.1)
    assert result["errors"] == {"base": "search_window"}


async def test_a_search_says_so_when_the_store_cannot_be_read(
    hass, loaded_entry, monkeypatch, tmp_path
):
    def unreadable(_path: str) -> bytes:
        raise OSError("offline")

    from wizard_support import submit

    result = await _search_form(hass, loaded_entry, monkeypatch, tmp_path, unreadable)
    result = await submit(manager(hass), result, unit="weeks", count=2, export_rate=0.1)
    assert result["errors"] == {"base": "search_store"}


async def test_the_results_can_be_left_without_adding_a_plan(
    hass, loaded_entry, monkeypatch, tmp_path
):
    from wizard_support import submit

    result = await _search_form(hass, loaded_entry, monkeypatch, tmp_path)
    result = await submit(manager(hass), result, unit="weeks", count=2, export_rate=0.1)
    result = await submit(manager(hass), result)
    assert result["step_id"] == "shadow_menu"
    assert CONF_SHADOW_TARIFFS not in loaded_entry.options


async def test_a_plan_the_saved_rates_cannot_hold_stays_on_the_results(
    hass, loaded_entry, monkeypatch, tmp_path
):
    from wizard_support import submit

    from custom_components.givenergy_inverter_manager.core.wizard_store import StoreChoice
    from custom_components.givenergy_inverter_manager.wizard import shadow_search_steps

    monkeypatch.setattr(shadow_search_steps, "choose_tariff", lambda *_a, **_k: StoreChoice())
    result = await _search_form(hass, loaded_entry, monkeypatch, tmp_path)
    result = await submit(manager(hass), result, unit="weeks", count=2, export_rate=0.1)
    result = await submit(manager(hass), result, plan="p/plan/all")
    assert result["step_id"] == "shadow_search_results"
    assert result["errors"] == {"base": "search_cannot_hold"}


def test_the_ranking_lists_the_best_and_always_the_current_plan() -> None:
    from datetime import date

    from utility_tariffs_lib.tariffranking import (
        Ranked,
        SearchResult,
    )

    from custom_components.givenergy_inverter_manager.wizard.shadow_search_steps import (
        ranking_text,
    )

    ranked = tuple(
        Ranked("current" if n == 15 else f"p{n}", f"Plan {n}", n * 10.0, n * 1.0, n)
        for n in range(1, 16)
    )
    day = date(2026, 11, 1)
    text = ranking_text(SearchResult(ranked, 15, day, day, 1, 1, day, 0), "€")
    lines = text.splitlines()
    assert len(lines) == 11
    assert lines[0].startswith("1. Plan 1")
    assert lines[-1] == "15. Plan 15: €150.00 (your plan)"


async def test_a_search_with_no_plan_to_compare_says_so(hass, loaded_entry, monkeypatch, tmp_path):
    from wizard_support import submit

    result = await _search_form(hass, loaded_entry, monkeypatch, tmp_path, closed_to_new=True)
    result = await submit(manager(hass), result, unit="weeks", count=2, export_rate=0.1)
    assert result["errors"] == {"base": "search_nothing"}
