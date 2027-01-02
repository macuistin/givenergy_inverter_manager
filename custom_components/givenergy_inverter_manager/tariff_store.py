"""
tariff_store.py - reads the maintained tariff store for the setup and options screens.

The store client (`utility_tariffs_lib.tariffstore.AsyncStore`) is async and takes the web session
it reads through, so nothing here blocks the event loop and no thread is involved:

- A file is asked of the tariff service first, which hands it out encrypted with its key. The
  library does the asking and the opening. When the service cannot give the countries index, the
  saved copy answers for up to a week. After that, and for any file with no saved copy, the public
  store is read.
- Files are fetched through Home Assistant's shared web session, so the host's proxy and
  certificate settings apply.
- What was read is kept in a folder under `.storage`, so a tariff in use is downloaded once and can
  be read again with no network. The folder's file work runs in a worker thread inside the cache.
- Calls take turns, one at a time per install, because the daily update check and the plan ranking
  can ask for the same file together and share one cache folder.

A request to the service carries an anonymous id of this install (a hash, not shared with other
integrations) and the integration and library versions. No usage and no settings are sent. The
public store is asked for static file paths only.
Home Assistant imports are lazy, as in `slot_store.py`, so the unit tests do not need them.
"""

from __future__ import annotations

import asyncio
import logging
import weakref
from collections.abc import Awaitable, Callable
from datetime import date
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import TYPE_CHECKING, Any, TypeVar

from utility_tariffs_lib.tariff import TariffDefinition, parse_definition
from utility_tariffs_lib.tariffstore import (
    AsyncFolderCache,
    AsyncStore,
    StoreError,
    session_reader,
)

from .const import (
    DEFAULT_TARIFF_FILES_URL,
    DEFAULT_TARIFF_SERVICE_URL,
    DEFAULT_TARIFF_STORE_URL,
    DOMAIN,
    INTEGRATION_VERSION,
)
from .core.wizard_store import StorePlan

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

_LOG = logging.getLogger(__name__)
_T = TypeVar("_T")
REQUEST_TIMEOUT_S = 30
# Shorter for the service: the public store is behind it and answers if it does not.
SERVICE_TIMEOUT_S = 10
ROOT_INDEX = "index.json"
# While the service fails, a saved countries index younger than this beats the public store.
SAVED_INDEX_MAX_AGE_S = 7 * 86_400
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


def _service_fetch(session: Any) -> Callable[[str, dict[str, str]], Awaitable[bytes]]:
    """How the library's service reader fetches: any failure is an OSError."""
    from aiohttp import ClientError

    async def fetch(url: str, headers: dict[str, str]) -> bytes:
        try:
            async with asyncio.timeout(SERVICE_TIMEOUT_S):
                async with session.get(url, headers=headers) as reply:
                    reply.raise_for_status()
                    body: bytes = await reply.read()
                    return body
        except ClientError as error:
            raise OSError(str(error)) from error

    return fetch


def _library_version() -> str:
    try:
        return version("utility-tariffs-lib")
    except PackageNotFoundError:  # pragma: no cover - the library is a requirement
        return "unknown"


# DEPRECATED: the public store behind the service. Remove it, with `_reader` and
# DEFAULT_TARIFF_STORE_URL, in the minor release after the first one that reads through the service.
# tests/test_tariff_service.py must still show that the service is asked first.
def _cache_before_store(
    service: Callable[[str], Awaitable[bytes]],
    store_read: Callable[[str], Awaitable[bytes]],
    cache: AsyncFolderCache,
) -> Callable[[str], Awaitable[bytes]]:
    """The service, then the saved copy, then the public store.

    Only the countries index is ever asked for again. Failing it here makes the library answer from
    the saved one, whose checksums match the saved files. Any other file is asked for only when no
    saved copy is the right one, so the public store is the only place left."""

    async def read(path: str) -> bytes:
        try:
            return await service(path)
        except OSError:
            if path == ROOT_INDEX:
                age = await cache.age(ROOT_INDEX)
                if age is not None and age < SAVED_INDEX_MAX_AGE_S:
                    raise
        return await store_read(path)

    return read


async def _through_service(
    hass: HomeAssistant,
    store_read: Callable[[str], Awaitable[bytes]],
    cache: AsyncFolderCache,
) -> Callable[[str], Awaitable[bytes]]:
    """The service first, or the store alone when there is no service."""
    if not (DEFAULT_TARIFF_SERVICE_URL and DEFAULT_TARIFF_FILES_URL):
        return store_read
    try:
        # Imported here: a library loaded before an upgrade may not have these yet, and then the
        # store alone is read until the next restart.
        from utility_tariffs_lib.tariffstore import (
            AsyncServiceReader,
            Endpoints,
            Who,
            install_id,
        )
    except ImportError:
        return store_read
    from homeassistant.helpers import instance_id

    who = Who(
        # Hashed with the domain, so another integration on this Home Assistant has its own id.
        install=install_id(f"{await instance_id.async_get(hass)}/{DOMAIN}"),
        lib=await hass.async_add_executor_job(_library_version),
        integration=f"givenergy/{INTEGRATION_VERSION}",
    )
    service = AsyncServiceReader(
        Endpoints(service=DEFAULT_TARIFF_SERVICE_URL, files=DEFAULT_TARIFF_FILES_URL),
        who,
        _service_fetch(_home_assistant_session(hass)),
    )
    return _cache_before_store(service, store_read, cache)


def _service_first(
    hass: HomeAssistant,
    store_read: Callable[[str], Awaitable[bytes]],
    cache: AsyncFolderCache,
) -> Callable[[str], Awaitable[bytes]]:
    """A reader that sets the service up on its first read, which needs the instance id."""
    ready: list[Callable[[str], Awaitable[bytes]]] = []

    async def read(path: str) -> bytes:
        if not ready:
            ready.append(await _through_service(hass, store_read, cache))
        return await ready[0](path)

    return read


_LOCKS: weakref.WeakKeyDictionary[Any, asyncio.Lock] = weakref.WeakKeyDictionary()


def _lock_of(hass: Any) -> asyncio.Lock:
    if hass not in _LOCKS:
        _LOCKS[hass] = asyncio.Lock()
    return _LOCKS[hass]


class TariffStoreAccess:
    """The store as the screens use it: awaitable calls that never block the event loop."""

    def __init__(self, hass: HomeAssistant, store: AsyncStore | None = None) -> None:
        self._hass = hass
        if store is None:
            cache = AsyncFolderCache(Path(hass.config.path(".storage", CACHE_FOLDER)))
            read = _service_first(hass, _reader(hass, DEFAULT_TARIFF_STORE_URL), cache)
            store = AsyncStore(read, cache)
        self._store = store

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
