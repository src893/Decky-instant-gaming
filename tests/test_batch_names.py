import asyncio
import json
import logging
from collections.abc import Sequence
from datetime import timedelta
from typing import cast

import aiohttp
import pytest
from tests.fakes import FakeClock, FakeProvider, make_board
from tests.fakes_http import FakeHttp, FakeResponse
from tests.memory_stores import MemoryNames

from decky_ig.application.caching_names import HIT_TTL, CachingNameResolver
from decky_ig.application.name_warmer import NameWarmer
from decky_ig.application.quote_service import QuoteService
from decky_ig.application.resilient import ResilientBatchNames
from decky_ig.application.resolver import BatchResolver
from decky_ig.application.settings_service import SettingsService
from decky_ig.domain.circuit_breaker import CircuitBreaker
from decky_ig.domain.errors import ProviderUnavailableError, StorageError
from decky_ig.domain.models import GameRef, NameEntry
from decky_ig.domain.ports import NameStore
from decky_ig.infrastructure.http_session import LazySession
from decky_ig.infrastructure.instant_gaming.rate_limiter import RateLimiter
from decky_ig.infrastructure.json_settings import JsonSettingsStore
from decky_ig.infrastructure.steam.batch_names import (
    CHUNK_SIZE,
    GET_ITEMS,
    SteamBatchNames,
)


def _source(route: FakeResponse | Exception) -> tuple[SteamBatchNames, FakeHttp]:
    http = FakeHttp({GET_ITEMS: route})
    session = LazySession(lambda: cast(aiohttp.ClientSession, http))
    return SteamBatchNames(session, RateLimiter(0)), http


def _items(*items: object) -> FakeResponse:
    return FakeResponse(body=json.dumps({"response": {"store_items": items}}).encode())


def test_names_come_from_one_request_in_english() -> None:
    route = _items({"appid": 220, "name": " Half-Life 2 "}, {"id": 730, "name": "CS2"})
    source, http = _source(route)
    assert asyncio.run(source.english_names([220, 730])) == {
        220: "Half-Life 2",
        730: "CS2",
    }
    assert len(http.requests) == 1
    sent = json.loads(str(http.requests[0][1]["params"]["input_json"]))  # type: ignore[index]
    assert sent["ids"] == [{"appid": 220}, {"appid": 730}]
    assert sent["context"]["language"] == "english"


@pytest.mark.parametrize(
    "item",
    [{"appid": 5}, {"appid": 5, "name": "  "}, {"appid": 5, "name": 3}],
)
def test_an_app_without_a_usable_name_is_a_known_miss(item: dict[str, object]) -> None:
    source, _ = _source(_items(item))
    assert asyncio.run(source.english_names([5])) == {5: None}


@pytest.mark.parametrize(
    "item", ["text", {"name": "No id"}, {"appid": True, "name": "Bool"}]
)
def test_items_without_an_app_id_are_ignored(item: object) -> None:
    source, _ = _source(_items(item))
    assert asyncio.run(source.english_names([5])) == {}


@pytest.mark.parametrize(
    "body", [b"[]", b'{"response": []}', b'{"response": {"store_items": null}}']
)
def test_an_unexpected_shape_gives_no_names(body: bytes) -> None:
    source, _ = _source(FakeResponse(body=body))
    assert asyncio.run(source.english_names([5])) == {}


def test_large_lists_are_split_into_chunks() -> None:
    source, http = _source(_items())
    asyncio.run(source.english_names(list(range(CHUNK_SIZE * 2 + 1))))
    assert len(http.requests) == 3


def test_an_empty_list_sends_nothing() -> None:
    source, http = _source(_items())
    assert asyncio.run(source.english_names([])) == {}
    assert http.requests == []


@pytest.mark.parametrize(
    "route",
    [
        FakeResponse(429),
        FakeResponse(body=b"not json"),
        aiohttp.ClientError("down"),
        TimeoutError(),
    ],
)
def test_failures_are_provider_unavailable(route: FakeResponse | Exception) -> None:
    source, _ = _source(route)
    with pytest.raises(ProviderUnavailableError):
        asyncio.run(source.english_names([1]))


class FakeSource:
    def __init__(self, names: dict[int, str | None] | Exception) -> None:
        self.names = names
        self.asked: list[Sequence[int]] = []

    async def english_names(self, app_ids: Sequence[int]) -> dict[int, str | None]:
        self.asked.append(list(app_ids))
        if isinstance(self.names, Exception):
            raise self.names
        return self.names


def _warm(
    source: FakeSource, clock: FakeClock | None = None
) -> tuple[NameWarmer, CachingNameResolver, MemoryNames]:
    store = MemoryNames()
    cache = CachingNameResolver(FakeSource({}), store, clock or FakeClock())  # type: ignore[arg-type]
    return NameWarmer(cache, source), cache, store


def test_warming_stores_every_answer_including_misses() -> None:
    source = FakeSource({1: "Hades", 2: None})
    warmer, _, store = _warm(source)
    asyncio.run(warmer.prefetch([1, 2]))
    assert source.asked == [[1, 2]]
    assert store.get(1) == NameEntry("Hades", store.get(1).fetched_at)  # type: ignore[union-attr]
    assert store.get(2) == NameEntry(None, store.get(2).fetched_at)  # type: ignore[union-attr]


def test_a_warmed_name_is_served_without_a_single_request() -> None:
    source = FakeSource({1: "Hades"})
    warmer, cache, _ = _warm(source)
    asyncio.run(warmer.prefetch([1]))
    assert asyncio.run(cache.english_name(1)) == "Hades"


def test_cached_and_repeated_ids_are_not_asked_again() -> None:
    source = FakeSource({2: "Two"})
    warmer, cache, _ = _warm(source)
    asyncio.run(cache.remember_name(1, "One"))
    asyncio.run(warmer.prefetch([1, 2, 2]))
    asyncio.run(warmer.prefetch([1, 2]))
    assert source.asked == [[2]]


def test_stale_names_are_asked_again() -> None:
    clock = FakeClock()
    source = FakeSource({1: "Hades"})
    warmer, cache, _ = _warm(source, clock)
    asyncio.run(cache.remember_name(1, "Old"))
    clock.advance(HIT_TTL + timedelta(seconds=1))
    asyncio.run(warmer.prefetch([1]))
    assert source.asked == [[1]]


def test_a_failing_batch_is_logged_and_left_to_the_single_lookups(
    caplog: pytest.LogCaptureFixture,
) -> None:
    source = FakeSource(ProviderUnavailableError("down"))
    warmer, _, store = _warm(source)
    with caplog.at_level(logging.INFO):
        asyncio.run(warmer.prefetch([1]))
        asyncio.run(warmer.prefetch([1]))
    assert store.get(1) is None
    assert len(source.asked) == 1
    assert "batch failed" in caplog.text


def test_a_success_is_logged(caplog: pytest.LogCaptureFixture) -> None:
    warmer, _, _ = _warm(FakeSource({1: "A"}))
    with caplog.at_level(logging.INFO):
        asyncio.run(warmer.prefetch([1, 2]))
    assert "batch ok (2 asked, 1 answered)" in caplog.text


class BrokenNames:
    def get(self, _app_id: int) -> NameEntry | None:
        raise StorageError

    def put(self, _app_id: int, _entry: NameEntry) -> None:
        raise StorageError


def test_a_failing_name_store_does_not_break_warming() -> None:
    source = FakeSource({1: "A"})
    cache = CachingNameResolver(FakeSource({}), cast(NameStore, BrokenNames()))  # type: ignore[arg-type]
    asyncio.run(NameWarmer(cache, source).prefetch([1]))
    assert source.asked == [[1]]


def test_the_resilient_batch_shares_the_failure_policy() -> None:
    clock = FakeClock()
    breaker = CircuitBreaker(clock, 1, timedelta(minutes=2))
    source = FakeSource(ProviderUnavailableError("down"))
    names = ResilientBatchNames(source, breaker)
    for _ in range(3):
        with pytest.raises(ProviderUnavailableError):
            asyncio.run(names.english_names([1]))
    assert len(source.asked) == 1


class SpyWarmer:
    def __init__(self) -> None:
        self.calls: list[Sequence[int]] = []

    async def prefetch(self, app_ids: Sequence[int]) -> None:
        self.calls.append(list(app_ids))


def _resolver(tmp_path: object, warmer: SpyWarmer | None) -> BatchResolver:
    settings = SettingsService(JsonSettingsStore(tmp_path / "s.json"))  # type: ignore[operator]
    return BatchResolver(QuoteService(FakeProvider()), make_board(settings), warmer)


def test_the_resolver_warms_the_names_of_every_pending_game(tmp_path: object) -> None:
    warmer = SpyWarmer()
    games = [GameRef(i, f"G{i}") for i in range(1, 21)]
    asyncio.run(_resolver(tmp_path, warmer).resolve(games, limit=8))
    assert warmer.calls == [list(range(1, 21))]


def test_nothing_pending_means_nothing_warmed(tmp_path: object) -> None:
    warmer = SpyWarmer()
    asyncio.run(_resolver(tmp_path, warmer).resolve([]))
    assert warmer.calls == []
