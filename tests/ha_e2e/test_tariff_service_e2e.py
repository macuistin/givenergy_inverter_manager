"""In a real Home Assistant the tariff store reader asks the tariff service first, with its own id."""

from __future__ import annotations

import pytest
from homeassistant.core import HomeAssistant
from utility_tariffs_lib.tariffstore import StoreError

from custom_components.givenergy_inverter_manager import tariff_store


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

    def get(self, url: str, **kwargs: object) -> Reply:
        self.asked.append((url, dict(kwargs.get("headers") or {})))  # type: ignore[call-overload]
        return Reply(url)


async def test_the_countries_list_is_asked_of_the_service_then_the_public_store(
    hass: HomeAssistant, monkeypatch: pytest.MonkeyPatch, tmp_path: object
) -> None:
    session = Session()
    public: list[str] = []

    async def unreachable(path: str) -> bytes:
        public.append(path)
        raise OSError(path)

    monkeypatch.setattr(tariff_store, "_home_assistant_session", lambda _hass: session)
    monkeypatch.setattr(tariff_store, "_reader", lambda *_args, **_kwargs: unreachable)
    monkeypatch.setattr(tariff_store, "DEFAULT_TARIFF_SERVICE_URL", "https://ha.powercompare.org")
    monkeypatch.setattr(hass.config, "config_dir", str(tmp_path))

    with pytest.raises(StoreError):
        await tariff_store.TariffStoreAccess(hass).async_countries()

    assert len(session.asked) == 1, session.asked
    service, headers = session.asked[0]
    assert service == "https://ha.powercompare.org/v2/index?path=v1/electricity/index.json"
    assert headers["X-Tariffs-Integration"].startswith("givenergy/")
    assert len(headers["X-Tariffs-Install"]) == 64
    assert public == ["index.json"]
