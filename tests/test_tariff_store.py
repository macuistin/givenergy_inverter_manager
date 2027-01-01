"""The tariff store as the screens use it: awaitable, cached, and fetched without blocking."""

from __future__ import annotations

import asyncio
from datetime import date
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from utility_tariffs_lib.tariffstore import (
    AsyncFolderCache,
    AsyncStore,
    StoreError,
    folder_reader,
)

from custom_components.givenergy_inverter_manager.tariff_store import (
    TariffStoreAccess,
    _reader,
)
from tests.support.building import build_store
from tests.support.store_fixtures import country, tariff, write_store

DAY = date(2026, 11, 12)


class FakeHass:
    """Runs executor jobs inline, as far as the access class can tell."""

    def __init__(self, loop: asyncio.AbstractEventLoop | None = None) -> None:
        self.loop = loop
        self.config = SimpleNamespace(path=lambda *parts: str(Path("/nonexistent", *parts)))

    async def async_add_executor_job(self, func: Any, *args: Any) -> Any:
        return func(*args)


@pytest.fixture
def tariffs(tmp_path: Path) -> Path:
    folder = write_store(tmp_path)
    build_store(folder)
    return folder


def _async(read: Any) -> Any:
    async def fetch(path: str) -> bytes:
        return read(path)

    return fetch


def _access(tariffs: Path, cache: Path) -> TariffStoreAccess:
    store = AsyncStore(_async(folder_reader(tariffs)), AsyncFolderCache(cache))
    return TariffStoreAccess(FakeHass(), store)  # type: ignore[arg-type]


async def test_lists_countries_providers_tariffs_and_areas(tariffs: Path, tmp_path: Path) -> None:
    access = _access(tariffs, tmp_path / "cache")
    assert "IE" in await access.async_countries()
    providers = await access.async_providers("IE")
    assert list(providers) == ["p"]
    tariff_ids = await access.async_tariffs("IE", "p", DAY)
    assert list(tariff_ids) == ["plan"]
    assert list(await access.async_areas("IE", "p", "plan", DAY)) == ["rural", "urban"]


async def test_the_definition_is_parsed_and_priced_from_the_store(
    tariffs: Path, tmp_path: Path
) -> None:
    definition = await _access(tariffs, tmp_path / "cache").async_definition("IE", "p", "plan", DAY, "urban")
    assert definition.country == "IE"
    assert definition.currency == "EUR"


async def test_a_tariff_already_read_is_still_readable_with_no_network(
    tariffs: Path, tmp_path: Path
) -> None:
    cache = tmp_path / "cache"
    await _access(tariffs, cache).async_definition("IE", "p", "plan", DAY, "urban")

    async def unreachable(path: str) -> bytes:
        raise OSError("no network")

    offline = TariffStoreAccess(
        FakeHass(),  # type: ignore[arg-type]
        AsyncStore(unreachable, AsyncFolderCache(cache), max_age=0),
    )
    definition = await offline.async_definition("IE", "p", "plan", DAY, "urban")
    assert definition.country == "IE"
    assert offline.offline


async def test_a_store_never_read_and_unreachable_is_an_error(tmp_path: Path) -> None:
    async def unreachable(path: str) -> bytes:
        raise OSError("no network")

    access = TariffStoreAccess(
        FakeHass(),  # type: ignore[arg-type]
        AsyncStore(unreachable, AsyncFolderCache(tmp_path / "cache")),
    )
    with pytest.raises(StoreError):
        await access.async_countries()


def test_the_reader_refuses_a_store_that_is_not_https() -> None:
    with pytest.raises(ValueError, match="https"):
        _reader(FakeHass(), "http://example.invalid/tariffs", lambda _hass: object())  # type: ignore[arg-type]


async def test_the_reader_fetches_through_the_web_session() -> None:
    seen: list[str] = []

    class Reply:
        def raise_for_status(self) -> None:
            return None

        async def read(self) -> bytes:
            return b"{}"

        async def __aenter__(self) -> Reply:
            return self

        async def __aexit__(self, *args: Any) -> None:
            return None

    class Session:
        def get(self, url: str, **kwargs: Any) -> Reply:
            seen.append(url)
            return Reply()

    read = _reader(
        FakeHass(),  # type: ignore[arg-type]
        "https://example.invalid/tariffs/",
        lambda _hass: Session(),
    )
    assert await read("index.json") == b"{}"
    assert seen == ["https://example.invalid/tariffs/index.json"]


async def test_the_default_access_reads_from_the_store_over_https(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from custom_components.givenergy_inverter_manager import tariff_store

    monkeypatch.setattr(tariff_store, "_home_assistant_session", lambda _hass: object())
    hass = FakeHass()
    hass.config = SimpleNamespace(path=lambda *parts: str(tmp_path.joinpath(*parts)))
    access = TariffStoreAccess(hass)  # type: ignore[arg-type]
    assert access.offline is False


async def test_a_refresh_reads_the_countries_index_again(tariffs: Path, tmp_path: Path) -> None:
    access = _access(tariffs, tmp_path / "cache")
    await access.async_countries()
    await access.async_refresh()
    assert "IE" in await access.async_countries()


async def test_a_network_error_becomes_an_os_error_for_the_client() -> None:
    from aiohttp import ClientConnectionError

    class Session:
        def get(self, url: str, **kwargs: Any) -> Any:
            raise ClientConnectionError("down")

    read = _reader(FakeHass(), "https://example.invalid/t", lambda _hass: Session())  # type: ignore[arg-type]
    with pytest.raises(OSError, match="down"):
        await read("index.json")


def test_the_default_session_is_homes_assistants_shared_one(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import sys
    from types import ModuleType

    module = ModuleType("homeassistant.helpers.aiohttp_client")
    module.async_get_clientsession = lambda hass: ("session", hass)  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "homeassistant.helpers.aiohttp_client", module)
    from custom_components.givenergy_inverter_manager.tariff_store import _home_assistant_session

    assert _home_assistant_session("hass") == ("session", "hass")  # type: ignore[arg-type]


async def test_two_readers_of_one_install_never_read_the_store_at_the_same_time() -> None:
    """The update check and the plan ranking share one client, so their reads take turns."""
    running = 0
    overlap = 0

    async def call() -> int:
        nonlocal running, overlap
        running += 1
        overlap = max(overlap, running)
        await asyncio.sleep(0.01)
        running -= 1
        return 1

    hass = FakeHass()
    one = TariffStoreAccess(hass, object())  # type: ignore[arg-type]
    two = TariffStoreAccess(hass, object())  # type: ignore[arg-type]
    await asyncio.gather(one._run(call), two._run(call), one._run(call))
    assert overlap == 1


async def test_the_store_names_the_plan_that_took_over_and_the_day_the_old_one_ended(
    tmp_path: Path,
) -> None:
    folder = write_store(tmp_path, {
        "p/plan/1.json": tariff(effective_from="2026-01-01", effective_to="2026-06-01", replaced_by="p/next"),
        "p/next/1.json": tariff(effective_from="2026-06-01", name="Next"),
    })
    build_store(folder)
    access = _access(folder, tmp_path / "cache")

    assert await access.async_replaced_by("IE", "p", "plan") == ("p", "next")
    assert await access.async_replaced_by("IE", "p", "next") is None
    assert await access.async_last_day("IE", "p", "plan") == date(2026, 6, 1)
    assert await access.async_last_day("IE", "p", "next") is None


async def test_only_whole_bill_plans_open_to_me_are_comparable(tmp_path: Path) -> None:
    folder = write_store(tmp_path, {
        "p/whole/1.json": tariff(),
        "p/grid/1.json": tariff(component="network"),
        "p/energy/1.json": tariff(component="supply"),
        "p/closed/1.json": tariff(closed_to_new=True),
        "p/north/1.json": tariff(regions=["IE-D"]),
        "p/south/1.json": tariff(regions=["IE-CO"]),
    }, block={**country(), "regions": {"IE-D": {"name": "Dublin"}, "IE-CO": {"name": "Cork"}}})
    build_store(folder)
    access = _access(folder, tmp_path / "cache")
    assert len(await access.async_tariffs("IE", "p", DAY)) == 6
    assert sorted(await access.async_comparable("IE", "p", DAY, ())) == ["north", "south", "whole"]
    assert sorted(await access.async_comparable("IE", "p", DAY, ("IE-D",))) == ["north", "whole"]
    assert await access.async_limits("IE", "p", "north") == (("IE-D",), None)
    assert await access.async_limits("IE", "p", "grid") == ((), "network")
    assert await access.async_limits("IE", "gone", "plan") == ((), None)
