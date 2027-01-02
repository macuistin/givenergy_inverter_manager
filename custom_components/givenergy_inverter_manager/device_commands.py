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
from datetime import date, datetime, timedelta, timezone
from typing import TYPE_CHECKING, Any, Literal

from .config_helpers import effective_config
from .const import (
    CONF_BATTERY_CAPACITY,
    CONF_BATTERY_POWER,
    CONF_BATTERY_SOC,
    CONF_GRID_POWER,
    CONF_HOUSE_LOAD,
    CONF_SOLAR_POWER,
    DEVICE_MAX_KWH_PER_HOUR,
    DEVICE_POOL_WARMUP_DAYS,
    DOMAIN,
)
from .core.device_book import Battery, Rates, Span, day_of, device_costs, home_days
from .services import loaded_entries

if TYPE_CHECKING:
    from homeassistant.components.websocket_api.connection import ActiveConnection
    from homeassistant.core import HomeAssistant
    from utility_ha_lib.prefs import Device, DeviceList

    from .coordinator import GivEnergyCoordinator

WS_COSTS = f"{DOMAIN}/devices"
WS_LIST = f"{DOMAIN}/devices_list"
WS_CHANGE = f"{DOMAIN}/devices_change"
TODAY, WEEK, BILL = "today", "week", "bill"
RANGES = (TODAY, WEEK, BILL)
# `take` and `leave` name a whole device. The rest name one sensor.
CHANGES = ("take", "leave", "add", "hide", "show", "name")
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


def _top(moment: datetime) -> datetime:
    return moment.astimezone(timezone.utc).replace(minute=0, second=0, microsecond=0)


async def _read(
    hass: HomeAssistant,
    sensors: list[str],
    since: datetime,
    period: Literal["5minute", "hour"],
) -> dict[str, dict[datetime, float]]:
    """The kWh of each sensor in each hour from *since*, from Home Assistant's statistics."""
    from homeassistant.components.recorder.statistics import (  # noqa: PLC0415
        statistics_during_period,
    )
    from homeassistant.helpers.recorder import get_instance  # noqa: PLC0415

    rows = await get_instance(hass).async_add_executor_job(
        statistics_during_period,
        hass,
        since,
        None,
        set(sensors),
        period,
        {"energy": "kWh"},
        {"change"},
    )
    found: dict[str, dict[datetime, float]] = {}
    for sensor, steps in rows.items():
        hours = found.setdefault(sensor, {})
        for row in steps:
            kwh = row.get("change")
            if kwh is None or not 0 <= kwh <= DEVICE_MAX_KWH_PER_HOUR:
                continue  # a reset or a jump
            hour = _top(datetime.fromtimestamp(row["start"], timezone.utc))
            hours[hour] = hours.get(hour, 0.0) + float(kwh)
    return found


async def device_hours(
    hass: HomeAssistant, sensors: list[str], since: datetime, now: datetime
) -> dict[str, dict[datetime, float]]:
    """The kWh of each device in each hour. An hour is written once it is over, so until then
    the five-minute statistics stand in."""
    if not sensors or "recorder" not in hass.config.components:
        return {sensor: {} for sensor in sensors}
    minutes = await _read(hass, sensors, max(since, _top(now) - timedelta(days=1)), "5minute")
    hours = await _read(hass, sensors, since, "hour")
    return {sensor: {**minutes.get(sensor, {}), **hours.get(sensor, {})} for sensor in sensors}


async def costs_of(
    hass: HomeAssistant, coordinator: GivEnergyCoordinator, devices: list[Device], asked: str
) -> dict[str, Any] | None:
    """What each device shown cost over the range asked for, or None with nothing recorded."""
    from homeassistant.util import dt as dt_util  # noqa: PLC0415
    from utility_devices_lib.costs import holders  # noqa: PLC0415

    now = dt_util.now()
    bill_start = coordinator.data.month_start_time if coordinator.data else ""
    span = span_of(asked, now.date(), bill_start)
    warmup = span.first - timedelta(days=DEVICE_POOL_WARMUP_DAYS)
    history = coordinator.energy_history.between(warmup, span.last)
    if not history:
        return None
    cfg = effective_config(coordinator.entry)
    capacity = cfg.get(CONF_BATTERY_CAPACITY)
    rates = Rates(cfg, str(dt_util.get_default_time_zone()))
    days = await hass.async_add_executor_job(
        home_days, history, rates, Battery(float(capacity) if capacity else None)
    )
    shown = [device.id for device in devices if not device.hidden]
    inside = holders({d.id: d.inside for d in devices if d.inside}, shown)
    hours = await device_hours(hass, shown, dt_util.start_of_local_day(span.first), now)
    found = await hass.async_add_executor_job(device_costs, days, span, hours, inside)
    if found is not None:
        names = {device.id: device.name for device in devices}
        for row in found["devices"]:
            row["name"] = names[row["id"]]
    return found


async def change(
    hass: HomeAssistant, devices: DeviceList, cfg: Mapping[str, Any], asked: Mapping[str, Any]
) -> None:
    """Make the one change asked for."""
    what, named = asked["change"], asked["device"]
    name = asked.get("name", "").strip()
    if what == "take":
        await devices.take(named, inverter_meters(hass, cfg))
    elif what == "leave":
        await devices.leave(named, inverter_meters(hass, cfg))
    elif what == "add":
        await devices.add(named, name, None)
    elif what == "name":
        await devices.rename(named, name)
    else:
        await devices.hide(named, hidden=what == "hide")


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
    return {"groups": await _device_list(hass).groups(inverter_meters(hass, cfg))}


async def _costs(
    hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
) -> None:
    if (coordinator := _coordinator(hass, connection, msg)) is None:
        return
    devices = await _device_list(hass).devices()
    connection.send_result(
        msg["id"],
        {
            "listed": len(devices),
            "costs": await costs_of(hass, coordinator, devices, msg["range"]),
        },
    )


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

    costs: dict[Any, Any] = {
        vol.Required("type"): WS_COSTS,
        vol.Optional("range", default=BILL): vol.In(RANGES),
    }
    listed: dict[Any, Any] = {vol.Required("type"): WS_LIST}
    changed: dict[Any, Any] = {
        vol.Required("type"): WS_CHANGE,
        vol.Required("change"): vol.In(CHANGES),
        vol.Required("device"): str,
        vol.Optional("name"): vol.All(str, vol.Length(max=MAX_NAME)),
    }
    for command in (
        websocket_command(costs)(async_response(_costs)),
        require_admin(websocket_command(listed)(async_response(_list))),
        require_admin(websocket_command(changed)(async_response(_change))),
    ):
        websocket_api.async_register_command(hass, command)
