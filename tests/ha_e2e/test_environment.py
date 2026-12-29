"""The test environment matches what the installed Home Assistant pins."""

from __future__ import annotations

from importlib.metadata import version

from scripts.install_ha_bluetooth_pin import bluetooth_pin


def test_habluetooth_is_the_version_home_assistant_pins() -> None:
    assert f"habluetooth=={version('habluetooth')}" == bluetooth_pin()
