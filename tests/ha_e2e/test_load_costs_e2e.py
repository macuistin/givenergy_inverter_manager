"""The per-load costs end to end: unavailable power readings, and long-term statistics over midnight.

The costs are added up from the power readings each cycle. A reading that is unavailable counts
as no power, so it is never charged at its last value. The statistics test uses a real recorder
(the plugin's recorder_mock, an in-memory SQLite database).
"""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from conftest import CHEAP_NIGHT, GRID, full_config_data
from homeassistant.components.recorder.statistics import statistics_during_period
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import State, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.helpers.recorder import get_instance
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed
from pytest_homeassistant_custom_component.components.recorder.common import (
    async_wait_recording_done,
    do_adhoc_statistics,
)

from custom_components.givenergy_inverter_manager.const import DOMAIN

# House load 800 W plus the car at 7.2 kW, all imported from the grid in the cheap-rate window.
EV_NIGHT = replace(CHEAP_NIGHT, name="ev_cheap_night", grid_w=-8000.0, load_w=8000.0)

POWER = "sensor.myenergi_zappi_internal_load_ct1"
ZAPPI = {
    "sensor.myenergi_zappi_plug_status": "EV Connected",
    "sensor.myenergi_zappi_status": "Boosting",
    POWER: "7200",
    "sensor.myenergi_zappi_charge_added_session": "3.2",
    "sensor.myenergi_zappi_serial_number": "21637627",
    "select.myenergi_zappi_charge_mode": "Fast",
}
DUBLIN = ZoneInfo("Europe/Dublin")


@pytest.fixture
def scenario():
    return EV_NIGHT


@pytest.fixture(autouse=True)
def _enable_custom_integrations(recorder_mock, enable_custom_integrations):
    """Start the recorder before hass, which the plugin's recorder fixtures require."""
    return None


async def _set_up(hass):
    for entity_id, value in ZAPPI.items():
        hass.states.async_set(entity_id, value)
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="GivEnergy Inverter Manager",
        data=full_config_data(),
        unique_id="ab1234g567",
        version=1,
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED
    return entry


async def _cycles(hass, entry, freezer, count: int) -> None:
    for _ in range(count):
        freezer.tick(timedelta(seconds=60))
        await entry.runtime_data.async_refresh()
        await hass.async_block_till_done()


def _totals(entry) -> tuple[float, float, float, float]:
    """Today's import cost, EV energy, EV cost and house cost."""
    today = entry.runtime_data.data.today
    return today.total_import_cost, today.zappi_kwh, today.zappi_cost, today.house_cost


async def test_an_unavailable_charger_power_is_not_charged_at_its_last_value(
    hass_in_scenario, service_calls, freezer
):
    hass = hass_in_scenario
    entry = await _set_up(hass)
    await _cycles(hass, entry, freezer, 4)
    import_cost, ev_kwh, ev_cost, house_cost = _totals(entry)
    assert ev_cost > 0

    hass.states.async_set(POWER, "unavailable")
    await _cycles(hass, entry, freezer, 5)
    later_import, later_ev_kwh, later_ev_cost, later_house = _totals(entry)

    assert later_ev_kwh == pytest.approx(ev_kwh)
    assert later_ev_cost == pytest.approx(ev_cost)
    # The grid still imports, so the money lands on the rest of the house.
    assert later_import > import_cost
    assert later_house - house_cost == pytest.approx(later_import - import_cost)

    hass.states.async_set(POWER, "7200")
    await _cycles(hass, entry, freezer, 1)
    assert _totals(entry)[2] > later_ev_cost


async def test_an_unavailable_grid_power_adds_no_cost(hass_in_scenario, service_calls, freezer):
    hass = hass_in_scenario
    entry = await _set_up(hass)
    await _cycles(hass, entry, freezer, 4)
    import_cost, _, ev_cost, house_cost = _totals(entry)
    assert import_cost > 0

    hass.states.async_set(GRID, "unavailable")
    await _cycles(hass, entry, freezer, 5)

    later = _totals(entry)
    assert (later[0], later[2], later[3]) == pytest.approx((import_cost, ev_cost, house_cost))


async def test_the_charging_cost_statistics_add_up_across_midnight(
    hass_in_scenario, service_calls, freezer
):
    hass = hass_in_scenario
    before_midnight = datetime(2026, 12, 15, 23, 55, 0, tzinfo=DUBLIN)
    freezer.move_to(before_midnight)
    entry = await _set_up(hass)
    entity_id = er.async_get(hass).async_get_entity_id(
        "sensor", DOMAIN, f"{entry.entry_id}_zappi_cost_today"
    )

    published: list[State] = []

    @callback
    def _published(event) -> None:
        published.append(event.data["new_state"])

    async_track_state_change_event(hass, [entity_id], _published)

    await _cycles(hass, entry, freezer, 4)  # to 23:59
    freezer.move_to(datetime(2026, 12, 16, 0, 0, 0, tzinfo=DUBLIN))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()
    await _cycles(hass, entry, freezer, 4)  # to 00:04

    # The last value of the old day, whenever its final cycle ran, and the new day so far.
    first_reset = published[0].attributes["last_reset"]
    closing = float([s for s in published if s.attributes["last_reset"] == first_reset][-1].state)
    new_day = float(hass.states.get(entity_id).state)
    assert closing > 0
    assert new_day > 0
    assert published[-1].attributes["last_reset"] != first_reset

    freezer.move_to(datetime(2026, 12, 16, 0, 6, 0, tzinfo=DUBLIN))
    await async_wait_recording_done(hass)
    periods = (before_midnight, datetime(2026, 12, 16, 0, 0, 0, tzinfo=DUBLIN))
    for period in periods:
        do_adhoc_statistics(hass, start=dt_util.as_utc(period))
        await async_wait_recording_done(hass)
    stats = await get_instance(hass).async_add_executor_job(
        statistics_during_period,
        hass,
        dt_util.as_utc(before_midnight),
        None,
        {entity_id},
        "5minute",
        None,
        {"state", "sum"},
    )

    # The reset to zero starts a new period, so it is not counted as money handed back.
    last = stats[entity_id][-1]
    assert last["state"] == pytest.approx(new_day)
    assert last["sum"] == pytest.approx(closing + new_day, abs=1e-3)
