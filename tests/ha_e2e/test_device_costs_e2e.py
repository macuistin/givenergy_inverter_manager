"""The Devices page's websocket commands in a real Home Assistant.

The recorder is the real one (the plugin's recorder_mock, an in-memory SQLite database).
"""

from __future__ import annotations

from datetime import timedelta

import pytest
from homeassistant.components.energy.data import async_get_manager
from homeassistant.components.recorder.models import StatisticData, StatisticMeanType
from homeassistant.components.recorder.statistics import async_import_statistics
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.components.recorder.common import (
    async_wait_recording_done,
)
from utility_tariffs_lib.tariff.slots import SlotEnergy

from custom_components.givenergy_inverter_manager.const import DOMAIN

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
