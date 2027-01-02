"""The Devices page's websocket commands in a real Home Assistant.

The recorder is the real one (the plugin's recorder_mock, an in-memory SQLite database).
"""

from __future__ import annotations

from datetime import timedelta

import pytest
from homeassistant.components.energy.data import async_get_manager
from homeassistant.components.recorder.models import StatisticData, StatisticMeanType
from homeassistant.components.recorder.statistics import async_import_statistics
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.components.recorder.common import (
    async_wait_recording_done,
)
from utility_tariffs_lib.tariff.slots import SlotEnergy

from custom_components.givenergy_inverter_manager.const import CONF_HOUSE_LOAD, DOMAIN
from custom_components.givenergy_inverter_manager.device_commands import (
    device_hours,
    inverter_meters,
)

WASHER = "sensor.washer_energy"


@pytest.fixture(autouse=True)
def _enable_custom_integrations(recorder_mock, enable_custom_integrations):
    """The recorder must be set up before hass, so it comes first here."""


@pytest.fixture
async def washer(hass, loaded_entry):
    assert await async_setup_component(hass, "energy", {})
    await async_get_manager(hass)
    hass.states.async_set(
        WASHER,
        "12",
        {
            "device_class": "energy",
            "state_class": "total_increasing",
            "unit_of_measurement": "kWh",
            "friendly_name": "Washer energy",
        },
    )


async def _ask(client, number, kind, **fields):
    await client.send_json({"id": number, "type": f"{DOMAIN}/{kind}", **fields})
    response = await client.receive_json()
    assert response["success"], response
    return response["result"]


def _record_use(hass, entry, kwh: float) -> None:
    """One hour of use an hour ago, in the slot history and in the washer's statistics."""
    start = dt_util.utcnow().replace(minute=0, second=0, microsecond=0) - timedelta(hours=1)
    entry.runtime_data.energy_history.record(
        SlotEnergy(flows={"import": 2.0}, loads={"house": 2.0}),
        start,
        start + timedelta(minutes=30),
    )
    async_import_statistics(
        hass,
        {
            "source": "recorder",
            "statistic_id": WASHER,
            "name": None,
            "unit_of_measurement": "kWh",
            "unit_class": "energy",
            "has_sum": True,
            "mean_type": StatisticMeanType.NONE,
        },
        [
            StatisticData(start=start - timedelta(hours=1), sum=10.0, state=10.0),
            StatisticData(start=start, sum=10.0 + kwh, state=10.0 + kwh),
        ],
    )


async def test_a_device_added_from_the_list_is_costed(
    hass, loaded_entry, washer, hass_ws_client
):
    client = await hass_ws_client(hass)
    groups = (await _ask(client, 1, "devices_list"))["groups"]
    assert [g["where"] for g in groups if g["id"] == WASHER] == ["new"]
    assert not [g for g in groups if "givtcp" in g["id"]]

    groups = (await _ask(client, 2, "devices_change", change="take", device=WASHER))["groups"]
    assert [g["where"] for g in groups if g["id"] == WASHER] == ["in"]

    _record_use(hass, loaded_entry, 0.5)
    await async_wait_recording_done(hass)
    found = await _ask(client, 3, "devices", range="today")

    assert found["listed"] == 1
    (row,) = found["costs"]["devices"]
    assert row["id"] == WASHER
    assert row["kwh"] == pytest.approx(0.5)
    assert row["cost"] > 0


async def test_a_device_left_out_is_not_costed(hass, loaded_entry, washer, hass_ws_client):
    client = await hass_ws_client(hass)
    await _ask(client, 1, "devices_change", change="take", device=WASHER)
    groups = (await _ask(client, 2, "devices_change", change="leave", device=WASHER))["groups"]
    assert [g["where"] for g in groups if g["id"] == WASHER] == ["out"]

    _record_use(hass, loaded_entry, 0.5)
    await async_wait_recording_done(hass)
    found = await _ask(client, 3, "devices", range="today")

    assert found["costs"]["devices"] == []


async def test_only_an_administrator_changes_the_list(
    hass, loaded_entry, washer, hass_ws_client, hass_read_only_access_token
):
    client = await hass_ws_client(hass, hass_read_only_access_token)
    await client.send_json({"id": 1, "type": f"{DOMAIN}/devices_list"})
    response = await client.receive_json()
    assert response["error"]["code"] == "unauthorized"


async def test_the_bill_and_week_ranges_end_today(
    hass, loaded_entry, washer, hass_ws_client
):
    client = await hass_ws_client(hass)
    await _ask(client, 1, "devices_change", change="take", device=WASHER)
    _record_use(hass, loaded_entry, 0.5)
    await async_wait_recording_done(hass)
    today = dt_util.now().date()

    week = await _ask(client, 2, "devices", range="week")
    bill = await _ask(client, 3, "devices")

    assert week["costs"]["first"] == (today - timedelta(days=6)).isoformat()
    assert week["costs"]["last"] == bill["costs"]["last"] == today.isoformat()
    assert bill["costs"]["first"] <= today.isoformat()


async def test_with_nothing_recorded_there_are_no_costs(
    hass, loaded_entry, washer, hass_ws_client, monkeypatch
):
    history = loaded_entry.runtime_data.energy_history
    monkeypatch.setattr(history, "between", lambda first, last: [])
    client = await hass_ws_client(hass)

    found = await _ask(client, 1, "devices", range="today")

    assert found == {"listed": 0, "costs": None}


async def test_a_sensor_is_added_renamed_hidden_and_shown(
    hass, loaded_entry, washer, hass_ws_client
):
    client = await hass_ws_client(hass)

    async def names(number, change, **fields):
        result = await _ask(
            client, number, "devices_change", change=change, device=WASHER, **fields
        )
        return [s for g in result["groups"] for s in g["sensors"] if s["id"] == WASHER]

    assert (await names(1, "add", name="Washer"))[0]["name"] == "Washer"
    assert (await names(2, "name", name="Laundry"))[0]["name"] == "Laundry"
    await names(3, "hide")
    await async_wait_recording_done(hass)
    hidden = await _ask(client, 4, "devices", range="today")
    await names(5, "show")
    shown = await _ask(client, 6, "devices", range="today")

    assert hidden["costs"] is None or hidden["costs"]["devices"] == []
    assert shown["listed"] == 1


async def test_an_unknown_device_is_an_error(hass, loaded_entry, washer, hass_ws_client):
    client = await hass_ws_client(hass)

    await client.send_json(
        {"id": 1, "type": f"{DOMAIN}/devices_change", "change": "take", "device": "sensor.nope"}
    )
    response = await client.receive_json()

    assert response["error"]["code"] == "not_found"


async def test_nothing_is_answered_once_the_integration_is_unloaded(
    hass, loaded_entry, washer, hass_ws_client
):
    client = await hass_ws_client(hass)
    assert await hass.config_entries.async_unload(loaded_entry.entry_id)
    for number, fields in enumerate(
        [
            {"type": f"{DOMAIN}/devices"},
            {"type": f"{DOMAIN}/devices_list"},
            {"type": f"{DOMAIN}/devices_change", "change": "take", "device": WASHER},
        ],
        start=1,
    ):
        await client.send_json({"id": number, **fields})
        response = await client.receive_json()
        assert response["error"]["code"] == "not_found"


async def test_the_inverters_own_meters_are_not_devices(hass, loaded_entry):
    owner = MockConfigEntry(domain="mqtt")
    owner.add_to_hass(hass)
    devices, entities = dr.async_get(hass), er.async_get(hass)
    inverter = devices.async_get_or_create(
        config_entry_id=owner.entry_id, identifiers={("mqtt", "inverter")}
    )
    battery = devices.async_get_or_create(
        config_entry_id=owner.entry_id,
        identifiers={("mqtt", "battery")},
    )
    devices.async_update_device(battery.id, via_device_id=inverter.id)
    plug = devices.async_get_or_create(
        config_entry_id=owner.entry_id, identifiers={("mqtt", "plug")}
    )
    sensors = {}
    for device in (inverter, battery, plug):
        (name,) = (i[1] for i in device.identifiers)
        entry = entities.async_get_or_create(
            "sensor", "mqtt", name, device_id=device.id, suggested_object_id=f"{name}_energy"
        )
        hass.states.async_set(entry.entity_id, "1")
        sensors[name] = entry.entity_id

    found = inverter_meters(hass, {CONF_HOUSE_LOAD: sensors["inverter"]})

    assert sorted(found) == sorted([sensors["inverter"], sensors["battery"]])


async def test_a_counter_reset_is_left_out(hass, loaded_entry, washer):
    hour = dt_util.utcnow().replace(minute=0, second=0, microsecond=0) - timedelta(hours=3)
    async_import_statistics(
        hass,
        {
            "source": "recorder",
            "statistic_id": WASHER,
            "name": None,
            "unit_of_measurement": "kWh",
            "unit_class": "energy",
            "has_sum": True,
            "mean_type": StatisticMeanType.NONE,
        },
        [
            StatisticData(start=hour, sum=5.0, state=5.0),
            StatisticData(start=hour + timedelta(hours=1), sum=1000.0, state=1000.0),
            StatisticData(start=hour + timedelta(hours=2), sum=1001.0, state=1001.0),
        ],
    )
    await async_wait_recording_done(hass)

    found = await device_hours(hass, [WASHER], hour + timedelta(hours=1), dt_util.utcnow())

    assert list(found[WASHER].values()) == [pytest.approx(1.0)]
    assert await device_hours(hass, [], hour, dt_util.utcnow()) == {}
