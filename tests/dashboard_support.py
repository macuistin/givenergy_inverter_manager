"""
dashboard_support.py - shared fixtures for the dashboard generator tests.

The generator asks the entity registry which of our entities exist and are
enabled. FakeRegistry answers that from the real sensor descriptions, so a
"fresh install" registry has the same entities disabled that Home Assistant
disables on a new install. Entity IDs follow Home Assistant's naming rule for
entities with has_entity_name (device name slug + entity name slug), taken from
strings.json, so the example dashboard uses IDs a user would really see. The
real Home Assistant suite checks these IDs against a live registry.
"""

from __future__ import annotations

import importlib.util
import json
import re
from contextlib import contextmanager
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import yaml

from custom_components.givenergy_inverter_manager.const import (
    CONF_FORECAST_ENTITY,
    CONF_IMMERSION_SWITCH,
    CONF_IMMERSION_TEMP_SENSOR,
    CONF_INVERTER_TEMP_ENTITY,
)
from custom_components.givenergy_inverter_manager.core.devices import Device, installed_devices
from tests.helpers import PKG, ROOT

ENTRY_ID = "test_entry_123"
ADMIN_ID = "a0b1c2d3e4f5061728394a5b6c7d8e9f"
_SCRIPT = ROOT / "scripts" / "gen_sensor_docs.py"
_DEVICE_SLUG = "givenergy_inverter_manager"
# The device slug that starts the entity ID of an entity that needs this optional device.
_DEVICE_SLUGS = {
    Device.EV_CHARGER: "ev_charger",
    Device.IMMERSION_SWITCH: "immersion",
    Device.IMMERSION_SENSOR: "immersion",
    Device.IMMERSION_LOWER_SENSOR: "immersion",
    Device.IMMERSION_THERMOSTAT: "immersion",
    Device.CAR: "car",
}


def _switch_and_number_names() -> dict[str, tuple[str, str]]:
    """{unique id suffix: (domain, name)} for the switches, numbers and times, from strings.json.

    Each one has a translation key equal to its unique id suffix, so its name is a translation.
    """
    entity = json.loads((PKG / "strings.json").read_text(encoding="utf-8"))["entity"]
    return {
        key: (domain, value["name"])
        for domain in ("switch", "number", "time")
        for key, value in entity[domain].items()
    }


_OTHER_ENTITIES = _switch_and_number_names()

ALL_DEVICES = frozenset(Device)

# The Lovelace resources of an install that has power-flow-card-plus from HACS. The dashboard
# uses that card only when it is seen to be installed, so tests that look at the card start
# from this. A test that wants no resources, or unreadable ones, passes [] or None.
POWER_FLOW_RESOURCES = ["/hacsfiles/power-flow-card-plus/power-flow-card-plus.js"]

MINIMAL_CONFIG: dict = {}

FULL_CONFIG: dict = {
    CONF_IMMERSION_SWITCH: "switch.immersion_heater",
    CONF_IMMERSION_TEMP_SENSOR: "sensor.hot_water_cylinder_temperature",
    CONF_INVERTER_TEMP_ENTITY: "sensor.givtcp_ab1234g567_invertor_temperature",
    CONF_FORECAST_ENTITY: "sensor.energy_production_tomorrow",
}


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")


def _sensors() -> list[dict]:
    """Sensor facts read from sensor_descriptions/ by the docs generator."""
    spec = importlib.util.spec_from_file_location("gen_sensor_docs", _SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.load_sensors()


def _device_needed(key: str) -> Device | None:
    from custom_components.givenergy_inverter_manager.optional_devices import DEVICE_ENTITIES

    return next((e.requires for e in DEVICE_ENTITIES if e.key == key), None)


def default_entity_ids() -> dict[str, str]:
    """Return {unique id suffix: entity id} as Home Assistant would name them."""
    from custom_components.givenergy_inverter_manager.sensor_descriptions import (
        SENSOR_DESCRIPTIONS,
    )

    needs = {d.key: d.requires for d in SENSOR_DESCRIPTIONS}
    ids = {
        s[
            "key"
        ]: f"sensor.{_DEVICE_SLUGS.get(needs.get(s['key']), _DEVICE_SLUG)}_{_slug(s['name'])}"
        for s in _sensors()
    }
    for key, (domain, name) in _OTHER_ENTITIES.items():
        ids[key] = f"{domain}.{_DEVICE_SLUGS.get(_device_needed(key), _DEVICE_SLUG)}_{_slug(name)}"
    return ids


def midnight_reset_ids() -> set[str]:
    """Entity IDs of the sensors that fall back to zero at midnight."""
    ids = default_entity_ids()
    return {ids[s["key"]] for s in _sensors() if s["last_reset"] == "day"}


def disabled_by_default() -> set[str]:
    return {s["key"] for s in _sensors() if not s["enabled"]}


def keys_needing_devices() -> dict[str, str]:
    """{unique id suffix: the device it needs} for every entity that needs one."""
    from custom_components.givenergy_inverter_manager.optional_devices import DEVICE_ENTITIES
    from custom_components.givenergy_inverter_manager.sensor_descriptions import (
        SENSOR_DESCRIPTIONS,
    )

    needs = {d.key: d.requires.name for d in SENSOR_DESCRIPTIONS if d.requires is not None}
    needs.update({e.key: e.requires.name for e in DEVICE_ENTITIES})
    return needs


def keys_without_devices(devices: frozenset[Device]) -> set[str]:
    """The entities Home Assistant would not have created, given only these devices."""
    present = {d.name for d in devices}
    return {key for key, needed in keys_needing_devices().items() if needed not in present}


def devices_of(config: dict, ev_brand: str | None) -> frozenset[Device]:
    """The devices an install with this config and discovered charger has."""
    return installed_devices(config, ev_charger_found=ev_brand is not None)


class FakeRegistry:
    """The two entity registry calls the dashboard generator makes."""

    def __init__(
        self,
        *,
        entry_id: str = ENTRY_ID,
        enable_all: bool = False,
        enabled: set[str] = frozenset(),
        absent: set[str] = frozenset(),
        devices: frozenset[Device] = ALL_DEVICES,
    ) -> None:
        """A registry holding what Home Assistant creates: only the entities of these devices."""
        absent = set(absent) | keys_without_devices(devices)
        disabled = set() if enable_all else disabled_by_default() - set(enabled)
        names = {s["key"]: s["name"] for s in _sensors()} | {
            key: name for key, (_, name) in _OTHER_ENTITIES.items()
        }
        self._by_uid: dict[tuple[str, str], str] = {}
        self._entries: dict[str, SimpleNamespace] = {}
        for key, entity_id in default_entity_ids().items():
            if key in absent:
                continue
            domain = entity_id.split(".", 1)[0]
            self._by_uid[(domain, f"{entry_id}_{key}")] = entity_id
            self._entries[entity_id] = SimpleNamespace(
                entity_id=entity_id,
                name=None,
                original_name=names.get(key, key),
                disabled_by="integration" if key in disabled else None,
            )

    def async_get_entity_id(self, domain, platform, unique_id):
        return self._by_uid.get((domain, unique_id))

    def async_get(self, entity_id):
        return self._entries.get(entity_id)


def fake_entry(config: dict | None = None, ev_brand: str | None = None):
    """A config entry double holding this config and the EV charger brand the coordinator found."""
    entry = MagicMock()
    entry.entry_id = ENTRY_ID
    entry.data = dict(config or {})
    entry.options = {}
    entry.runtime_data = SimpleNamespace(ev_charger_brand=ev_brand)
    return entry


def fake_states_hass(
    states: tuple[str, ...] = (),
    entries: list | None = None,
    attributes: dict[str, dict] | None = None,
):
    """A hass double whose state machine knows the given entity ids.

    attributes gives some of them attributes, as {entity id: attributes}. The others have none.
    """
    attributes = attributes or {}

    def state(entity_id: str) -> SimpleNamespace:
        return SimpleNamespace(entity_id=entity_id, attributes=attributes.get(entity_id, {}))

    hass = MagicMock()
    hass.config_entries.async_entries.return_value = entries or []
    hass.states.get = lambda entity_id: state(entity_id) if entity_id in states else None
    hass.states.async_all = lambda domain: [
        state(entity_id) for entity_id in states if entity_id.startswith(f"{domain}.")
    ]
    return hass


class RecordingRegistry(FakeRegistry):
    """A FakeRegistry that remembers every unique ID suffix the generator asked for."""

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        self.requested: set[str] = set()

    def async_get_entity_id(self, domain, platform, unique_id):
        self.requested.add(unique_id.removeprefix(f"{ENTRY_ID}_"))
        return super().async_get_entity_id(domain, platform, unique_id)


@contextmanager
def fake_hass(
    config: dict | None = None,
    registry: FakeRegistry | None = None,
    states: tuple[str, ...] = (),
    ev_brand: str | None = None,
):
    """Yield a hass double wired to a fake registry, config entry and state machine.

    For code that finds the registry itself, as the dashboard strategy does.
    """
    entry = fake_entry(config, ev_brand)
    hass = fake_states_hass(states, [entry])
    with patch("homeassistant.helpers.entity_registry.async_get") as async_get:
        async_get.return_value = registry or FakeRegistry()
        yield hass


def view_cards(view: dict) -> list[dict]:
    """Every card of a sections view, in order, including cards nested in other cards."""
    out: list[dict] = []

    def walk(cards):
        for card in cards:
            out.append(card)
            walk(card.get("cards", []))

    for section in view.get("sections", []):
        walk(section["cards"])
    return out


def all_cards(views: list[dict]) -> list[dict]:
    """Every card of every view."""
    return [card for view in views for card in view_cards(view)]


class _TextDumper(yaml.SafeDumper):
    """SafeDumper that writes multi-line strings as literal blocks and never folds."""

    def ignore_aliases(self, data):
        return True


def _represent_str(dumper: yaml.SafeDumper, data: str):
    style = "|" if "\n" in data else None
    return dumper.represent_scalar("tag:yaml.org,2002:str", data, style=style)


_TextDumper.add_representer(str, _represent_str)


def dashboard_text(
    config: dict | None = None,
    registry: FakeRegistry | None = None,
    *,
    resources: list[str] | None = POWER_FLOW_RESOURCES,
    admin_ids: tuple[str, ...] = (ADMIN_ID,),
    is_admin: bool = True,
    ev_brand: str | None = "myenergi",
    states: tuple[str, ...] = (),
    attributes: dict[str, dict] | None = None,
    series_colours: bool = False,
) -> str:
    """The generated dashboard as YAML text, which is easy to search and to pin with a hash.

    Defaults: every feature configured, every sensor enabled. The integration writes no YAML
    file, so this dump exists only for the tests and the matrix golden.
    """
    dashboard = dashboard_dict(
        config,
        registry,
        resources=resources,
        admin_ids=admin_ids,
        is_admin=is_admin,
        ev_brand=ev_brand,
        states=states,
        attributes=attributes,
        series_colours=series_colours,
    )
    return dashboard_yaml(dashboard)


def dashboard_yaml(dashboard: dict) -> str:
    """Serialise a dashboard dict the way the matrix golden pins it."""
    return yaml.dump(
        dashboard,
        Dumper=_TextDumper,
        default_flow_style=False,
        allow_unicode=True,
        sort_keys=False,
        width=10_000,
    )


def dashboard_dict(
    config: dict | None = None,
    registry: FakeRegistry | None = None,
    *,
    resources: list[str] | None = POWER_FLOW_RESOURCES,
    admin_ids: tuple[str, ...] = (ADMIN_ID,),
    is_admin: bool = True,
    ev_brand: str | None = "myenergi",
    states: tuple[str, ...] = (),
    attributes: dict[str, dict] | None = None,
    series_colours: bool = False,
    look: str = "classic",
) -> dict:
    """The generated dashboard as a dict, before it is serialised.

    states are the other entity ids Home Assistant holds, and attributes the attributes of some
    of them. series_colours says the release draws a chart series in its own colour.
    """
    from custom_components.givenergy_inverter_manager.dashboard import HostFacts, build_dashboard

    config = FULL_CONFIG if config is None else config
    entry = fake_entry(config, ev_brand)
    registry = registry or FakeRegistry(enable_all=True, devices=devices_of(config, ev_brand))
    facts = HostFacts(resources, admin_ids, is_admin, series_colours, look)
    return build_dashboard(fake_states_hass(states, attributes=attributes), entry, facts, registry)
