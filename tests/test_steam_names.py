import asyncio
import json
from datetime import timedelta
from typing import cast

import aiohttp
import pytest
from tests.fakes import FakeClock
from tests.fakes_http import FakeHttp, FakeResponse

from decky_ig.application.caching_names import (
    HIT_TTL,
    CachingNameResolver,
)
from decky_ig.application.policies import MISS_TTL
from decky_ig.domain.errors import ProviderUnavailableError, StorageError
from decky_ig.domain.models import GameRef, NameEntry
from decky_ig.domain.ports import NameStore
from decky_ig.infrastructure.http_session import LazySession
from decky_ig.infrastructure.instant_gaming.provider import CatalogLookup
from decky_ig.infrastructure.instant_gaming.rate_limiter import RateLimiter
from decky_ig.infrastructure.steam.app_names import APP_DETAILS, SteamAppNames


def _names(route: FakeResponse | Exception) -> tuple[SteamAppNames, FakeHttp]:
    http = FakeHttp({APP_DETAILS: route})
    session = LazySession(lambda: cast(aiohttp.ClientSession, http))
    return SteamAppNames(session, RateLimiter(0)), http


def _answer(app_id: int, payload: object) -> FakeResponse:
    return FakeResponse(body=json.dumps({str(app_id): payload}).encode())


def test_the_english_name_is_read_from_the_store_api() -> None:
    route = _answer(7, {"success": True, "data": {"name": "  Elden Ring "}})
    names, http = _names(route)
    assert asyncio.run(names.english_name(7)) == "Elden Ring"
    assert http.requests[0][1]["params"] == {
        "appids": "7",
        "l": "english",
        "filters": "basic",
    }


@pytest.mark.parametrize(
    "payload",
    [{"success": False}, {"success": True, "data": {}}, {"success": True, "data": []}],
)
def test_an_app_without_a_name_gives_none(payload: object) -> None:
    names, _ = _names(_answer(7, payload))
    assert asyncio.run(names.english_name(7)) is None


@pytest.mark.parametrize(
    "route",
    [
        FakeResponse(429),
        FakeResponse(body=b"not json"),
        aiohttp.ClientError("down"),
        TimeoutError(),
    ],
)
def test_store_api_failures_are_provider_unavailable(
    route: FakeResponse | Exception,
) -> None:
    names, _ = _names(route)
    with pytest.raises(ProviderUnavailableError):
        asyncio.run(names.english_name(7))


class MemoryNames:
    def __init__(self) -> None:
        self.entries: dict[int, NameEntry] = {}

    def get(self, app_id: int) -> NameEntry | None:
        return self.entries.get(app_id)

    def put(self, app_id: int, entry: NameEntry) -> None:
        self.entries[app_id] = entry


class CountingNames:
    def __init__(self, name: str | None) -> None:
        self.name = name
        self.calls = 0

    async def english_name(self, _app_id: int) -> str | None:
        self.calls += 1
        return self.name


def test_names_are_cached_and_hits_outlive_misses() -> None:
    clock, inner = FakeClock(), CountingNames("Hades")
    resolver = CachingNameResolver(inner, MemoryNames(), clock)
    assert asyncio.run(resolver.english_name(1)) == "Hades"
    assert asyncio.run(resolver.english_name(1)) == "Hades"
    assert inner.calls == 1
    clock.advance(HIT_TTL + timedelta(seconds=1))
    asyncio.run(resolver.english_name(1))
    assert inner.calls == 2


def test_a_miss_is_retried_after_a_day() -> None:
    clock, inner = FakeClock(), CountingNames(None)
    resolver = CachingNameResolver(inner, MemoryNames(), clock)
    asyncio.run(resolver.english_name(1))
    asyncio.run(resolver.english_name(1))
    clock.advance(MISS_TTL + timedelta(seconds=1))
    asyncio.run(resolver.english_name(1))
    assert inner.calls == 2


class BrokenNames:
    def get(self, _app_id: int) -> NameEntry | None:
        raise StorageError

    def put(self, _app_id: int, _entry: NameEntry) -> None:
        raise StorageError


def test_a_failing_name_cache_is_bypassed() -> None:
    resolver = CachingNameResolver(CountingNames("X"), cast(NameStore, BrokenNames()))
    assert asyncio.run(resolver.english_name(1)) == "X"


class Catalog:
    def __init__(self, urls: dict[str, str]) -> None:
        self.urls = urls

    async def find(self, name_key: str) -> str | None:
        return self.urls.get(name_key)

    async def near(self, _name_key: str) -> list[str]:
        return []


RU = GameRef(1, "Ведьмак 3")


def test_lookup_falls_back_to_the_english_name_for_foreign_titles() -> None:
    lookup = CatalogLookup(
        Catalog({"thewitcher3": "url"}), CountingNames("The Witcher 3")
    )
    assert asyncio.run(lookup.url_for(RU)) == "url"


def test_lookup_does_not_ask_steam_when_the_title_already_matches() -> None:
    names = CountingNames("Other")
    lookup = CatalogLookup(Catalog({"hades": "url"}), names)
    assert asyncio.run(lookup.url_for(GameRef(1, "Hades"))) == "url"
    assert names.calls == 0


@pytest.mark.parametrize("english", [None, "Same Title"])
def test_lookup_gives_up_without_a_usable_english_name(english: str | None) -> None:
    lookup = CatalogLookup(Catalog({}), CountingNames(english))
    assert asyncio.run(lookup.url_for(GameRef(1, "Same Title"))) is None
    assert asyncio.run(CatalogLookup(Catalog({})).url_for(RU)) is None
