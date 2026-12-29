"""
stored_dashboard_options.py - which storage dashboard is kept current, and its look.
"""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import ServiceValidationError

from .const import (
    CONF_STORED_DASHBOARD_LOOK,
    CONF_STORED_DASHBOARD_URL_PATH,
    DASHBOARD_LOOK_CARDS,
    DASHBOARD_LOOKS,
    DOMAIN,
)
from .controls import async_set_option


def asked_look(call: ServiceCall) -> str | None:
    """The look the call names, or None when it names none."""
    look = call.data.get("look")
    if look not in (None, *DASHBOARD_LOOKS):
        raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="dashboard_unknown_look"
        )
    return look


def stored_dashboard_url_path(entry: ConfigEntry) -> str:
    """The URL path of the dashboard kept current, or an empty string when there is none."""
    return entry.options.get(CONF_STORED_DASHBOARD_URL_PATH) or ""


def stored_dashboard_look(entry: ConfigEntry) -> str:
    """The look of the dashboard kept current: the card unless classic was asked for."""
    return entry.options.get(CONF_STORED_DASHBOARD_LOOK) or DASHBOARD_LOOK_CARDS


def remember_stored_dashboard(
    hass: HomeAssistant, entry: ConfigEntry, url_path: str, look: str
) -> None:
    """Keep the dashboard at *url_path* current, with *look*."""
    if stored_dashboard_look(entry) != look:
        async_set_option(hass, entry, CONF_STORED_DASHBOARD_LOOK, look)
    if stored_dashboard_url_path(entry) != url_path:
        async_set_option(hass, entry, CONF_STORED_DASHBOARD_URL_PATH, url_path)


def forget_stored_dashboard(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Stop keeping a dashboard current."""
    async_set_option(hass, entry, CONF_STORED_DASHBOARD_URL_PATH, "")
