"""
tariff_store.py - reads the maintained tariff store for the setup and options screens.

The store client (`utility_tariffs_lib.tariffstore.AsyncStore`) is async and takes the web session
it reads through, so nothing here blocks the event loop and no thread is involved:

- Files are fetched through Home Assistant's shared web session, so the host's proxy and
  certificate settings apply.
- What was read is kept in a folder under `.storage`, so a tariff in use is downloaded once and can
  be read again with no network. The folder's file work runs in a worker thread inside the cache.
- Calls take turns, one at a time per install, because the daily update check and the plan ranking
  can ask for the same file together and share one cache folder.

Only static file paths are requested. Nothing about the install, its place or its usage is sent.
Home Assistant imports are lazy, as in `slot_store.py`, so the unit tests do not need them.
"""

from __future__ import annotations

import asyncio
import logging
import weakref
from collections.abc import Awaitable, Callable
from datetime import date
from pathlib import Path
from typing import TYPE_CHECKING, Any, TypeVar

from utility_tariffs_lib.tariff import TariffDefinition, parse_definition
from utility_tariffs_lib.tariffstore import (
    AsyncFolderCache,
    AsyncStore,
    StoreError,
    session_reader,
)

from .const import DEFAULT_TARIFF_STORE_URL, DOMAIN
from .core.wizard_store import StorePlan

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

_LOG = logging.getLogger(__name__)
_T = TypeVar("_T")
REQUEST_TIMEOUT_S = 30
CACHE_FOLDER = f"{DOMAIN}_tariff_store"


def _home_assistant_session(hass: HomeAssistant) -> Any:
    from homeassistant.helpers.aiohttp_client import async_get_clientsession

    return async_get_clientsession(hass)


def _reader(
    hass: HomeAssistant,
    base: str,
    get_session: Callable[[HomeAssistant], Any] | None = None,
) -> Callable[[str], Awaitable[bytes]]:
    """A reader that fetches through Home Assistant's web session. Raises ValueError unless the
    store is https. A failed request is an OSError to the client, which answers from its cache."""
    from aiohttp import ClientError

    session = (get_session or _home_assistant_session)(hass)
    return session_reader(session, base, timeout=REQUEST_TIMEOUT_S, errors=(ClientError,))


_LOCKS: weakref.WeakKeyDictionary[Any, asyncio.Lock] = weakref.WeakKeyDictionary()


def _lock_of(hass: Any) -> asyncio.Lock:
    if hass not in _LOCKS:
        _LOCKS[hass] = asyncio.Lock()
    return _LOCKS[hass]


class TariffStoreAccess:
    """The store as the screens use it: awaitable calls that never block the event loop."""

    def __init__(self, hass: HomeAssistant, store: AsyncStore | None = None) -> None:
        self._hass = hass
        self._store = store if store is not None else AsyncStore(
            _reader(hass, DEFAULT_TARIFF_STORE_URL),
            AsyncFolderCache(Path(hass.config.path(".storage", CACHE_FOLDER))),
        )

    @property
    def offline(self) -> bool:
        """True when the last read was answered from the cache because the store was unreachable."""
        return self._store.offline

    async def _run(self, call: Callable[[], Awaitable[_T]]) -> _T:
        # One read at a time per install. The daily update check and the plan ranking both read
        # the store and share one cache folder.
        async with _lock_of(self._hass):
            return await call()

    async def async_refresh(self) -> None:
        """Read the countries index again on the next call, whatever its age."""
        self._store.refresh()

    async def async_countries(self) -> dict[str, dict[str, Any]]:
        return await self._run(self._store.countries)

    async def async_providers(self, country: str) -> dict[str, str]:
        return await self._run(lambda: self._store.providers(country))

    async def async_tariffs(self, country: str, provider: str, on: date) -> dict[str, str]:
        return await self._run(lambda: self._store.tariffs(country, provider, on=on))

    async def async_limits(
        self, country: str, provider: str, tariff: str
    ) -> tuple[tuple[str, ...], str | None]:
        """(regions a plan is sold in, the part of a bill it prices). Both empty when it is sold
        everywhere and prices a whole bill, or when the store no longer lists it."""
        block = await self._run(lambda: self._store.country(country))
        entry = block["providers"].get(provider, {}).get("tariffs", {}).get(tariff, {})
        return tuple(entry.get("regions", ())), entry.get("component")

    async def async_comparable(
        self, country: str, provider: str, on: date, regions: tuple[str, ...]
    ) -> dict[str, str]:
        """The plans in force that price a whole bill, take new customers and are sold in one of
        `regions`. No regions means any region."""

        async def read() -> dict[str, str]:
            found: dict[str, str] = {}
            for region in regions or (None,):
                found |= await self._store.tariffs(
                    country, provider, on=on, region=region, open_to_new=True
                )
            for part in ("network", "supply"):
                for tariff in await self._store.tariffs(country, provider, on=on, component=part):
                    found.pop(tariff, None)
            return found

        return await self._run(read)

    async def async_areas(
        self, country: str, provider: str, tariff: str, on: date
    ) -> dict[str, str]:
        return await self._run(lambda: self._store.areas(country, provider, tariff, on))

    async def async_replaced_by(
        self, country: str, provider: str, tariff: str
    ) -> tuple[str, str] | None:
        """(provider, tariff) the store names as the plan that took over, or None."""
        block = await self._run(lambda: self._store.country(country))
        target = block["providers"][provider]["tariffs"][tariff].get("replaced_by")
        found, _, name = (target or "").partition("/")
        return (found, name) if name else None

    async def async_last_day(self, country: str, provider: str, tariff: str) -> date | None:
        """The day the newest revision of a tariff ends, or None while it is open."""
        block = await self._run(lambda: self._store.country(country))
        rows = block["providers"][provider]["tariffs"][tariff]["revisions"]
        ends = rows[max(rows, key=int)].get("effective_to")
        return date.fromisoformat(ends) if ends else None

    async def async_definition(  # noqa: PLR0913
        self,
        country: str,
        provider: str,
        tariff: str,
        on: date,
        area: str = "all",
        export: str | None = None,
    ) -> TariffDefinition:
        """The checked, parsed definition of one area of a tariff on a day."""
        plan = await self.async_plan(country, provider, tariff, on, area=area, export=export)
        return plan.definition

    async def async_plan(  # noqa: PLR0913
        self,
        country: str,
        provider: str,
        tariff: str,
        on: date,
        area: str = "all",
        export: str | None = None,
    ) -> StorePlan:
        """One area of a tariff on a day: the engine's document and its checked, parsed form."""
        document = await self._run(
            lambda: self._store.definition(
                country, provider, tariff, on, area=area, export=export
            )
        )
        return StorePlan(document, parse_definition(document), on)


__all__ = ["StoreError", "TariffStoreAccess"]
