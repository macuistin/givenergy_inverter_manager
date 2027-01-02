"""
strategy.py - serves the dashboard as a Lovelace strategy.

The dashboard is a strategy. Its whole configuration is:

    strategy:
      type: custom:givenergy-manager

The frontend loads a small JavaScript file from this integration. The file calls a websocket
command that builds the dashboard from the current registry and options each time the
dashboard opens, and lists the strategy under Community dashboards when a dashboard is added.

The command reads the connection's user to decide whether the Settings view is built. Nothing
else in the integration needs the strategy.

Home Assistant gives the browser one chance, 5 seconds, to find the strategy's element, and does
not try again. The script copes on its side: it asks again while the command is not ready yet,
and rebuilds the dashboard if it finds the timeout message on the page when it loads.

The script's element can also be lost in the browser. Home Assistant's own script replaces
window.customElements with a registry that starts empty, and only that registry is asked for
the strategy element. The script is small and often runs first, so an element defined before
the swap is in the old registry and the dashboard times out whatever the server does. A script
the browser has already kept runs sooner still. The script therefore defines its elements in
whichever registry is current, again and again for 30 seconds.

A page can also come without the script, and nothing in the page can mend that. Home Assistant
serves its page as soon as the web server is up, while integrations are still setting up, and a
page served before this one registered its script has no import for it. On https the browser's
service worker answers a load with the page it kept from the last one and fetches a new copy
for the next one, so a copy fetched in that window is served to the next load too. Either way
the dashboard times out until a second reload. The script is therefore also kept as a Lovelace
resource, which the page reads over the websocket on every load, whatever page it was served.
It has the same address as the page import, so the browser loads it once.
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Any

from homeassistant.core import HomeAssistant

from .const import (
    DASHBOARD_LOOK_CLASSIC,
    DASHBOARD_LOOKS,
    DOMAIN,
    INTEGRATION_VERSION,
)
from .dashboard import async_host_facts, build_dashboard
from .device_commands import register_device_commands
from .logging import get_logger
from .services import loaded_entries

if TYPE_CHECKING:
    from homeassistant.components.websocket_api.connection import ActiveConnection
    from homeassistant.helpers.http import HomeAssistantView

_LOG = get_logger(__name__)

WS_TYPE = f"{DOMAIN}/dashboard"
# The strategy type a dashboard names in its configuration.
STRATEGY_TYPE = "custom:givenergy-manager"
STRATEGY_URL_PATH = f"/{DOMAIN}/givenergy-manager-strategy.js"
STRATEGY_FILE = Path(__file__).parent / "frontend" / "givenergy-manager-strategy.js"
# The card the dashboard is drawn with: plain modules that import each other by name, so they
# are served under one folder. The strategy script loads the first.
CARD_URL_PATH = f"/{DOMAIN}/card"
CARD_DIR = STRATEGY_FILE.parent / "card"
CARD_FILES = frozenset(
    {
        "card.js",
        "charts.js",
        "data.js",
        "device_choose.js",
        "device_detail.js",
        "devices.js",
        "home_devices.js",
        "icons.js",
        "pages.js",
        "scene.js",
        "settings.js",
        "styles.js",
    }
)
_REGISTERED_KEY = f"{DOMAIN}_strategy_registered"
_EXTRA_MODULE_URL_KEY = "frontend_extra_module_url"
_LOVELACE_KEY = "lovelace"
RESOURCE_TYPE = "module"


async def async_dashboard_for_websocket(
    hass: HomeAssistant, *, is_admin: bool, look: str = DASHBOARD_LOOK_CLASSIC
) -> dict[str, Any] | None:
    """Return the dashboard dict for the first loaded config entry, or None if none is loaded.

    *is_admin* is whether the connection's user is an administrator. Only then does the
    dashboard hold the Settings view.
    """
    entries = loaded_entries(hass)
    if not entries:
        return None
    facts = await async_host_facts(hass, is_admin=is_admin, look=look)
    return build_dashboard(hass, entries[0], facts)


async def async_register_strategy(hass: HomeAssistant) -> None:
    """Register the websocket command and serve the strategy JavaScript.

    Safe to call on every entry setup: it registers once per Home Assistant run.
    """
    if hass.data.get(_REGISTERED_KEY):
        return
    hass.data[_REGISTERED_KEY] = True
    _register_websocket_command(hass)
    await _serve_strategy_file(hass)
    await async_sync_resource(hass)


def _register_websocket_command(hass: HomeAssistant) -> None:
    import voluptuous as vol  # noqa: PLC0415
    from homeassistant.components import websocket_api  # noqa: PLC0415
    from homeassistant.components.websocket_api.const import ERR_NOT_FOUND  # noqa: PLC0415
    from homeassistant.components.websocket_api.decorators import (  # noqa: PLC0415
        async_response,
        websocket_command,
    )

    # Home Assistant's newer releases name their own schema marker, and accept voluptuous's.
    # A script of an earlier release sends no look, and keeps the standard cards it knows.
    schema: dict[Any, Any] = {
        vol.Required("type"): WS_TYPE,
        vol.Optional("look", default=DASHBOARD_LOOK_CLASSIC): vol.In(DASHBOARD_LOOKS),
    }

    @websocket_command(schema)
    @async_response
    async def ws_dashboard(
        hass: HomeAssistant, connection: ActiveConnection, msg: dict[str, Any]
    ) -> None:
        # The authenticated user decides who sees Settings. The message can only choose the
        # look, so there is nothing in it a client could use to ask for that view.
        config = await async_dashboard_for_websocket(
            hass, is_admin=connection.user.is_admin, look=msg["look"]
        )
        if config is None:
            connection.send_error(
                msg["id"], ERR_NOT_FOUND, "GivEnergy Inverter Manager is not set up"
            )
            return
        connection.send_result(msg["id"], config)

    websocket_api.async_register_command(hass, ws_dashboard)
    register_device_commands(hass)


def strategy_module_url(hass: HomeAssistant) -> str:
    """The address the page imports the script from, and the Lovelace resource names.

    The version tells releases apart, so a page never keeps the script of an older release. The
    server answers `no-cache`, so a copy kept under one address is checked on each load.
    """
    return f"{STRATEGY_URL_PATH}?v={INTEGRATION_VERSION}"


def _lovelace_resources(hass: HomeAssistant) -> Any:
    """The Lovelace resource collection when it holds stored resources, else None.

    In YAML mode the user owns the resource list, so nothing is written to it.
    """
    data = hass.data.get(_LOVELACE_KEY)
    resources = (
        data.get("resources") if isinstance(data, dict) else getattr(data, "resources", None)
    )
    needed = ("async_get_info", "async_items", "async_create_item", "async_delete_item")
    if resources is None or not all(callable(getattr(resources, name, None)) for name in needed):
        return None
    return resources


def _own_resources(resources: Any) -> list[dict[str, Any]]:
    """The resources that point at this integration's script, whatever their version."""
    return [
        item
        for item in resources.async_items() or []
        if str(item.get("url", "")).split("?", 1)[0] == STRATEGY_URL_PATH
    ]


async def async_sync_resource(hass: HomeAssistant) -> None:
    """Keep one Lovelace resource for the script, at this release's address.

    A resource left by an older release is replaced, so the list never holds two. Where the
    resource list cannot be written, the page import alone loads the script.
    """
    resources = _lovelace_resources(hass)
    if resources is None:
        _LOG.debug("No stored Lovelace resources, so the strategy script is not added to them")
        return
    url = strategy_module_url(hass)
    try:
        await resources.async_get_info()
        found = _own_resources(resources)
        keep = next(
            (i for i in found if i.get("url") == url and i.get("type") == RESOURCE_TYPE), None
        )
        for item in found:
            if item is not keep:
                await resources.async_delete_item(item["id"])
        if keep is None:
            await resources.async_create_item({"res_type": RESOURCE_TYPE, "url": url})
    except Exception as err:  # noqa: BLE001
        _LOG.warning("Could not keep the strategy script in the Lovelace resources: %s", err)


async def async_remove_resource(hass: HomeAssistant) -> None:
    """Take the script out of the Lovelace resources, when the last config entry is removed."""
    resources = _lovelace_resources(hass)
    if resources is None:
        return
    try:
        await resources.async_get_info()
        for item in _own_resources(resources):
            await resources.async_delete_item(item["id"])
    except Exception as err:  # noqa: BLE001
        _LOG.warning("Could not remove the dashboard strategy script from the resources: %s", err)


def _view_base() -> type[HomeAssistantView]:
    """Home Assistant's view class, imported late so this module imports without a server."""
    try:
        from homeassistant.helpers.http import HomeAssistantView  # noqa: PLC0415
    except ImportError:  # releases before the view moved to helpers
        from homeassistant.components.http import (  # type: ignore[attr-defined, unused-ignore]  # noqa: PLC0415
            HomeAssistantView,
        )
    return HomeAssistantView


def _strategy_file_view() -> HomeAssistantView:
    """The view that serves the script. It is built here so this module imports without one."""
    from aiohttp import web  # noqa: PLC0415

    class StrategyFileView(_view_base()):  # type: ignore[misc]
        """The dashboard script. The browser asks the server whether its copy is current."""

        url = STRATEGY_URL_PATH
        name = f"{DOMAIN}:strategy_file"
        requires_auth = False

        async def get(self, request: web.Request) -> web.StreamResponse:
            # no-cache means keep a copy but check it first. The ETag makes the check a small
            # 304 while the file is unchanged, and a copy that is wrong mends itself on the next
            # load. A long lifetime would keep a wrong copy for weeks.
            return web.FileResponse(STRATEGY_FILE, headers={"Cache-Control": "no-cache"})

    view: HomeAssistantView = StrategyFileView()
    return view


def _card_file_view() -> HomeAssistantView:
    """The view that serves the card's modules, and nothing else from the folder."""
    from aiohttp import web  # noqa: PLC0415

    class CardFileView(_view_base()):  # type: ignore[misc]
        """One module of the dashboard card."""

        url = f"{CARD_URL_PATH}/{{filename}}"
        name = f"{DOMAIN}:card_file"
        requires_auth = False

        async def get(self, request: web.Request, filename: str) -> web.StreamResponse:
            if filename not in CARD_FILES:
                raise web.HTTPNotFound
            return web.FileResponse(CARD_DIR / filename, headers={"Cache-Control": "no-cache"})

    view: HomeAssistantView = CardFileView()
    return view


async def _serve_strategy_file(hass: HomeAssistant) -> None:
    if getattr(hass, "http", None) is None:
        _LOG.debug("No HTTP server, so the dashboard strategy file is not served")
        return
    try:
        hass.http.register_view(_strategy_file_view())
        hass.http.register_view(_card_file_view())
    except RuntimeError as err:
        _LOG.warning("Could not serve the dashboard strategy file: %s", err)
        return
    if _EXTRA_MODULE_URL_KEY not in hass.data:
        _LOG.debug("The frontend is not loaded, so the strategy file is not added to it")
        return
    from homeassistant.components import frontend  # noqa: PLC0415

    frontend.add_extra_js_url(hass, strategy_module_url(hass))
