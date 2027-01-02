"""The order a tariff file is asked for: the service, then the saved copy, then the public store."""

from __future__ import annotations

import sys
import types
from pathlib import Path
from typing import Any

import pytest
from utility_tariffs_lib.tariffstore import AsyncFolderCache

from custom_components.givenergy_inverter_manager import tariff_store
from custom_components.givenergy_inverter_manager.const import INTEGRATION_VERSION

WEEK = tariff_store.SAVED_INDEX_MAX_AGE_S


async def _fails(path: str) -> bytes:
    raise OSError(path)


async def _public(path: str) -> bytes:
    return b"public"


class Cache:
    def __init__(self, age: float | None) -> None:
        self._age = age

    async def age(self, _path: str) -> float | None:
        return self._age


async def test_the_service_answers_first() -> None:
    async def service(path: str) -> bytes:
        return b"service"

    read = tariff_store._cache_before_store(service, _fails, Cache(0))  # type: ignore[arg-type]
    assert await read("index.json") == b"service"


async def test_a_failed_index_is_answered_from_a_recent_saved_copy() -> None:
    read = tariff_store._cache_before_store(_fails, _public, Cache(WEEK - 1))  # type: ignore[arg-type]
    with pytest.raises(OSError):
        await read("index.json")


@pytest.mark.parametrize("age", [None, WEEK])
async def test_the_public_store_gives_the_index_when_no_recent_copy_is_saved(age: float | None) -> None:
    read = tariff_store._cache_before_store(_fails, _public, Cache(age))  # type: ignore[arg-type]
    assert await read("index.json") == b"public"


async def test_a_file_with_no_saved_copy_comes_from_the_public_store() -> None:
    read = tariff_store._cache_before_store(_fails, _public, Cache(0))  # type: ignore[arg-type]
    assert await read("ie/index.json") == b"public"


class Reply:
    def __init__(self, url: str) -> None:
        self._url = url

    async def __aenter__(self) -> Reply:
        return self

    async def __aexit__(self, *exc: object) -> None:
        return None

    def raise_for_status(self) -> None:
        raise OSError(self._url)


class Session:
    def __init__(self) -> None:
        self.asked: list[tuple[str, dict[str, str]]] = []

    def get(self, url: str, headers: dict[str, str]) -> Reply:
        self.asked.append((url, headers))
        return Reply(url)


class Hass:
    async def async_add_executor_job(self, job: Any, *args: Any) -> Any:
        return job(*args)


async def test_the_service_is_asked_first_and_told_who_asks(monkeypatch, tmp_path: Path) -> None:
    """Also what removing the public store must keep: the service is asked before anything else."""
    from utility_tariffs_lib.tariffstore import install_id

    async def _instance(_hass: object) -> str:
        return "instance"

    instance_id = types.SimpleNamespace(async_get=_instance)
    monkeypatch.setattr(sys.modules["homeassistant.helpers"], "instance_id", instance_id, raising=False)
    monkeypatch.setitem(sys.modules, "homeassistant.helpers.instance_id", instance_id)
    session = Session()
    monkeypatch.setattr(tariff_store, "_home_assistant_session", lambda _hass: session)
    cache = AsyncFolderCache(tmp_path)
    read = tariff_store._service_first(Hass(), _public, cache)  # type: ignore[arg-type]

    assert await read("ie/index.json") == b"public"
    url, headers = session.asked[0]
    assert url == "https://ha.powercompare.org/v2/index?prefix=v1/electricity/ie/"
    assert headers["X-Tariffs-Integration"] == f"givenergy/{INTEGRATION_VERSION}"
    assert headers["X-Tariffs-Install"] == install_id("instance/givenergy_inverter_manager")
    assert headers["X-Tariffs-Install"] != install_id("instance")


async def test_a_library_from_before_the_service_reads_the_public_store(monkeypatch, tmp_path: Path) -> None:
    import utility_tariffs_lib.tariffstore as store_lib

    monkeypatch.delattr(store_lib, "AsyncServiceReader")
    monkeypatch.delitem(sys.modules, "utility_tariffs_lib.tariffstore.service", raising=False)
    read = await tariff_store._through_service(Hass(), _public, AsyncFolderCache(tmp_path))  # type: ignore[arg-type]
    assert read is _public


async def test_no_service_address_reads_the_public_store(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setattr(tariff_store, "DEFAULT_TARIFF_SERVICE_URL", "")
    read = await tariff_store._through_service(Hass(), _public, AsyncFolderCache(tmp_path))  # type: ignore[arg-type]
    assert read is _public
