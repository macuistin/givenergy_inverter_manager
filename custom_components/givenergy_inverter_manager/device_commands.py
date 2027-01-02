"""device_commands.py: the websocket commands of the Devices page.

`<domain>/devices` gives what each device cost over today, seven days or this bill.
`<domain>/devices_list` gives the devices to choose from and `<domain>/devices_change` changes the
choice. Those two are for administrators only, as they read and write the Energy dashboard's list
of devices. Nothing here writes to the inverter, the immersion or the car.

The list of devices and its grouping are `utility_ha_lib`, and the cost maths is
`utility_devices_lib` (through `core/device_book.py`).
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import TYPE_CHECKING, Any

from .config_helpers import effective_config
from .const import (
    CONF_BATTERY_CAPACITY,
    CONF_BATTERY_POWER,
    CONF_BATTERY_SOC,
    CONF_GRID_POWER,
    CONF_HOUSE_LOAD,
    CONF_SOLAR_POWER,
    DEVICE_POOL_WARMUP_DAYS,
    DOMAIN,
)
from .core.device_book import (
    Battery,
    Rates,
    Span,
    day_of,
    device_costs,
    home_days,
    rates_since,
)
from .device_advice import more_of, ways_of
from .device_history import Query, by_hour, energy_steps, levels, top_of_hour
from .services import loaded_entries

if TYPE_CHECKING:
    from homeassistant.components.websocket_api.connection import ActiveConnection
    from homeassistant.core import HomeAssistant
    from utility_devices_lib.costs import HomeDay
    from utility_ha_lib.looks import Look
    from utility_ha_lib.prefs import Device, DeviceList

    from .coordinator import GivEnergyCoordinator

WS_COSTS = f"{DOMAIN}/devices"
WS_MORE = f"{DOMAIN}/device_more"
WS_WAYS = f"{DOMAIN}/device_ways"
WS_LIST = f"{DOMAIN}/devices_list"
WS_CHANGE = f"{DOMAIN}/devices_change"
TODAY, WEEK, BILL = "today", "week", "bill"
RANGES = (TODAY, WEEK, BILL)
# `take` and `leave` name a whole device. The rest name one sensor.
CHANGES = (
    "take", "leave", "add", "hide", "show", "name", "inside", "kind", "reading", "car", "awake",
)
MAX_NAME = 80
_INVERTER_KEYS = (
    CONF_SOLAR_POWER,
    CONF_BATTERY_SOC,
    CONF_BATTERY_POWER,
    CONF_GRID_POWER,
    CONF_HOUSE_LOAD,
)


def inverter_meters(hass: HomeAssistant, cfg: Mapping[str, Any]) -> list[str]:
    """The sensors of the inverter's own devices, which are the home's meters and not devices."""
    from homeassistant.helpers import device_registry as dr  # noqa: PLC0415
    from homeassistant.helpers import entity_registry as er  # noqa: PLC0415

    entities, devices = er.async_get(hass), dr.async_get(hass)
    own = set()
    for key in _INVERTER_KEYS:
        if (entry := entities.async_get(cfg.get(key) or "")) and entry.device_id:
            device = devices.async_get(entry.device_id)
            own |= {entry.device_id, getattr(device, "via_device_id", None)}
    own.discard(None)
    return [
        state.entity_id
        for state in hass.states.async_all("sensor")
        if (entry := entities.async_get(state.entity_id)) and entry.device_id
        # The battery and the meters hang off the inverter, or it off them.
        and (device := devices.async_get(entry.device_id))
        and (device.id in own or getattr(device, "via_device_id", None) in own)
    ]


def span_of(asked: str, today: date, bill_start: str) -> Span:
    """The days of the range asked for."""
    if asked == BILL and bill_start:
        return Span(day_of(bill_start), today)
    return Span(today - timedelta(days=6 if asked == WEEK else 0), today)


async def device_hours(
    hass: HomeAssistant, sensors: list[str], since: datetime, now: datetime
) -> dict[str, dict[datetime, float]]:
    """The kWh of each device in each hour. An hour is written once it is over, so until then
    the five-minute statistics stand in."""
    recent = max(since, top_of_hour(now) - timedelta(days=1))
    minutes = await energy_steps(hass, Query(sensors, recent, "5minute"))
    hours = await energy_steps(hass, Query(sensors, since, "hour"))
    return {
        sensor: {**by_hour(minutes.get(sensor, {})), **hours.get(sensor, {})} for sensor in sensors
    }


@dataclass(frozen=True)
class Home:
    """The devices of the home and the recorded days they are priced against."""

    coordinator: GivEnergyCoordinator
    devices: list[Device]
    looks: Mapping[str, Look]  # what is shown with each device that is not hidden
    inside: Mapping[str, str]

    @property
    def shown(self) -> list[str]:
        return list(self.looks)


async def home_of(hass: HomeAssistant, coordinator: GivEnergyCoordinator) -> Home:
    from utility_devices_lib.costs import holders  # noqa: PLC0415
    from utility_ha_lib.looks import Looks  # noqa: PLC0415

    listed = _device_list(hass)
    devices = await listed.devices()
    looks = Looks(hass, await listed.looks())
    shown = {d.id: looks.of(d.id, d.name) for d in devices if not d.hidden}
    inside = holders({d.id: d.inside for d in devices if d.inside}, list(shown))
    return Home(coordinator, devices, shown, inside)


async def priced_days(
    hass: HomeAssistant, home: Home, first: date, last: date
) -> tuple[Rates, list[HomeDay]]:
    """The hours from *first* to *last*, with the days before them to fill the battery."""
    from homeassistant.util import dt as dt_util  # noqa: PLC0415

    coordinator = home.coordinator
    warmup = first - timedelta(days=DEVICE_POOL_WARMUP_DAYS)
    history = coordinator.energy_history.between(warmup, last)
    cfg = effective_config(coordinator.entry)
    capacity = cfg.get(CONF_BATTERY_CAPACITY)
    rates = Rates(cfg, str(dt_util.get_default_time_zone()))
    if not history:
        return rates, []
    days = await hass.async_add_executor_job(
        home_days, history, rates, Battery(float(capacity) if capacity else None)
    )
    return rates, days


async def costs_of(hass: HomeAssistant, home: Home, asked: str) -> dict[str, Any] | None:
    """What each device shown cost over the range asked for, or None with nothing recorded."""
    from homeassistant.util import dt as dt_util  # noqa: PLC0415
    from utility_devices_lib.costs import apart  # noqa: PLC0415

    now = dt_util.now()
    data = home.coordinator.data
    span = span_of(asked, now.date(), data.month_start_time if data else "")
    _rates, days = await priced_days(hass, home, span.first, span.last)
    since = dt_util.start_of_local_day(span.first)
    hours = await device_hours(hass, home.shown, since, now)
    found = await hass.async_add_executor_job(device_costs, days, span, hours, home.inside)
    if found is None:
        return None
    names = {device.id: device.name for device in home.devices}
    for row in found["devices"]:
        row["name"] = names[row["id"]]
        row["look"] = home.looks[row["id"]].as_dict()
    asked_days = [day for day in days if span.first <= day.day <= span.last]
    await _add_cars(hass, home, found, (asked_days, apart(hours, home.inside)))
    return found


async def _add_cars(
    hass: HomeAssistant,
    home: Home,
    found: dict[str, Any],
    worked: tuple[list[HomeDay], Mapping[str, Mapping[datetime, float]]],
) -> None:
    """Give a charger's row what each of its cars took and cost."""
    from utility_devices_lib.cars import use_of  # noqa: PLC0415

    days, hours = worked
    fleets = {d: look.cars for d, look in home.looks.items() if look.cars}
    if not fleets or not days:
        return
    first = days[0].cells[0].hour
    sensors = [car.id for cars in fleets.values() for car in cars]
    read = await levels(hass, Query(sensors, first - timedelta(hours=1), "hour"))
    rates = rates_since(days, hours, first)
    for row in found["devices"]:
        cars = fleets.get(row["id"], ())
        mine = {car.id: read.get(car.id, []) for car in cars}
        used = use_of(mine, hours.get(row["id"], {}), rates, mine)
        row["cars"] = [
            {"id": car.id, "kwh": round(used[car.id].kwh, 3), "cost": round(used[car.id].cost, 2)}
            for car in cars
        ]


async def change(
    hass: HomeAssistant, devices: DeviceList, cfg: Mapping[str, Any], asked: Mapping[str, Any]
) -> None:
    """Make the one change asked for."""
    what, named = asked["change"], asked["device"]
    if what in ("take", "leave"):
        act = devices.take if what == "take" else devices.leave
        await act(named, inverter_meters(hass, cfg))
    elif what in _SENSOR_CHANGES:
        await _SENSOR_CHANGES[what](devices, named, asked)
    else:
        await devices.hide(named, hidden=what == "hide")


async def _add(devices: DeviceList, named: str, asked: Mapping[str, Any]) -> None:
    await devices.add(named, asked.get("name", "").strip(), asked.get("inside") or None)


async def _name(devices: DeviceList, named: str, asked: Mapping[str, Any]) -> None:
    await devices.rename(named, asked.get("name", "").strip())


async def _inside(devices: DeviceList, named: str, asked: Mapping[str, Any]) -> None:
    await devices.put_inside(named, asked.get("inside") or None)


async def _kind(devices: DeviceList, named: str, asked: Mapping[str, Any]) -> None:
    await devices.look(named, kind=asked["kind"])


async def _reading(devices: DeviceList, named: str, asked: Mapping[str, Any]) -> None:
    await devices.look(named, **{asked["role"]: asked.get("entity", "")})


async def _car(devices: DeviceList, named: str, asked: Mapping[str, Any]) -> None:
    await devices.car(named, asked["entity"], here=asked.get("here", True))


async def _awake(devices: DeviceList, named: str, asked: Mapping[str, Any]) -> None:
    await devices.look(named, awake=list(asked["awake"]))


_SENSOR_CHANGES = {
    "add": _add,
    "name": _name,
    "inside": _inside,
    "kind": _kind,
    "reading": _reading,
    "car": _car,
    "awake": _awake,
}


def _coordinator(
    hass: HomeAssistant, connection: ActiveConnection, msg: Mapping[str, Any]
) -> GivEnergyCoordinator | None:
    entries = loaded_entries(hass)
    if not entries:
        connection.send_error(msg["id"], "not_found", "GivEnergy Inverter Manager is not set up")
        return None
    coordinator: GivEnergyCoordinator = entries[0].runtime_data
    return coordinator


def _device_list(hass: HomeAssistant) -> DeviceList:
    from utility_ha_lib.prefs import DeviceList  # noqa: PLC0415

    return DeviceList(hass, DOMAIN)


async def _list_of(hass: HomeAssistant, cfg: Mapping[str, Any]) -> dict[str, Any]:
    """Everything the screen that chooses devices shows."""
    from utility_devices_lib.types import KINDS, Timing  # noqa: PLC0415
    from utility_ha_lib.looks import Looks  # noqa: PLC0415

    devices = _device_list(hass)
    groups = await devices.groups(inverter_meters(hass, cfg))
    looks = Looks(hass, await devices.looks())
    for group in groups:
        for sensor in group["sensors"]:
            sensor["look"] = looks.of(sensor["id"], sensor["name"]).as_dict()
    return {
        "groups": groups,
        "kinds": {
            name: {"roles": kind.roles, "awake": kind.timing is Timing.AWAKE}
            for name, kind in KINDS.items()
        },
        "choices": looks.choices(),
        "cars": looks.cars_here(),
    }


async def _costs(hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]) -> None:
    if (coordinator := _coordinator(hass, connection, msg)) is None:
        return
    home = await home_of(hass, coordinator)
    connection.send_result(
        msg["id"],
        {"listed": len(home.devices), "costs": await costs_of(hass, home, msg["range"])},
    )


async def _more(hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]) -> None:
    if (coordinator := _coordinator(hass, connection, msg)) is not None:
        home = await home_of(hass, coordinator)
        connection.send_result(msg["id"], await more_of(hass, home, msg["device"]))


async def _ways(hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]) -> None:
    if (coordinator := _coordinator(hass, connection, msg)) is not None:
        home = await home_of(hass, coordinator)
        connection.send_result(msg["id"], await ways_of(hass, home))


async def _list(hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]) -> None:
    if (coordinator := _coordinator(hass, connection, msg)) is not None:
        cfg = effective_config(coordinator.entry)
        connection.send_result(msg["id"], await _list_of(hass, cfg))


async def _change(hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]) -> None:
    from utility_ha_lib.prefs import UnknownDevice  # noqa: PLC0415

    if (coordinator := _coordinator(hass, connection, msg)) is None:
        return
    cfg = effective_config(coordinator.entry)
    try:
        await change(hass, _device_list(hass), cfg, msg)
    except UnknownDevice as err:
        connection.send_error(msg["id"], "not_found", str(err))
        return
    connection.send_result(msg["id"], await _list_of(hass, cfg))


def register_device_commands(hass: HomeAssistant) -> None:
    """Add the websocket commands the Devices page asks."""
    import voluptuous as vol  # noqa: PLC0415
    from homeassistant.components import websocket_api  # noqa: PLC0415
    from homeassistant.components.websocket_api.decorators import (  # noqa: PLC0415
        async_response,
        require_admin,
        websocket_command,
    )
    from utility_devices_lib.types import KINDS, ROLES  # noqa: PLC0415

    costs: dict[Any, Any] = {
        vol.Required("type"): WS_COSTS,
        vol.Optional("range", default=BILL): vol.In(RANGES),
    }
    more: dict[Any, Any] = {vol.Required("type"): WS_MORE, vol.Required("device"): str}
    ways: dict[Any, Any] = {vol.Required("type"): WS_WAYS}
    listed: dict[Any, Any] = {vol.Required("type"): WS_LIST}
    clock = vol.All(str, vol.Match(r"^([01]\d|2[0-3]):[0-5]\d$"))
    changed: dict[Any, Any] = {
        vol.Required("type"): WS_CHANGE,
        vol.Required("change"): vol.In(CHANGES),
        vol.Required("device"): str,
        vol.Optional("name"): vol.All(str, vol.Length(max=MAX_NAME)),
        vol.Optional("inside"): str,
        vol.Optional("kind"): vol.In(KINDS),
        vol.Optional("role"): vol.In(ROLES),
        vol.Optional("entity"): str,
        vol.Optional("here"): bool,
        vol.Optional("awake"): vol.ExactSequence([clock, clock]),
    }
    for command in (
        websocket_command(costs)(async_response(_costs)),
        websocket_command(more)(async_response(_more)),
        websocket_command(ways)(async_response(_ways)),
        require_admin(websocket_command(listed)(async_response(_list))),
        require_admin(websocket_command(changed)(async_response(_change))),
    ):
        websocket_api.async_register_command(hass, command)
