import asyncio
from datetime import timedelta
from pathlib import Path

from tests.fakes import FakeClock, FakeGateway, FakeProvider, FixedMarket, make_board

from decky_ig.application.caching_provider import CachingProvider
from decky_ig.application.quote_service import QuoteService
from decky_ig.application.refresh_desk import RefreshDesk
from decky_ig.application.resolver import BatchResolver
from decky_ig.application.settings_service import SettingsService
from decky_ig.application.watcher import BATCH_SIZE, WishlistWatcher
from decky_ig.domain.models import GameRef
from decky_ig.infrastructure.json_settings import JsonSettingsStore
from decky_ig.infrastructure.sqlite.database import Database
from decky_ig.infrastructure.sqlite.quote_store import SqliteQuoteStore

TTL = timedelta(hours=6)


def _games(count: int) -> list[GameRef]:
    return [GameRef(i, f"G{i}") for i in range(1, count + 1)]


def _watcher(
    tmp_path: Path, provider: FakeProvider, count: int
) -> tuple[WishlistWatcher, FakeGateway]:
    settings = SettingsService(JsonSettingsStore(tmp_path / "s.json"))
    gateway = FakeGateway(_games(count))
    resolver = BatchResolver(QuoteService(provider), make_board(settings))
    store = SqliteQuoteStore(Database(tmp_path / "q.db"))
    desk = RefreshDesk(gateway, store, resolver)
    return WishlistWatcher(gateway, resolver, settings, desk), gateway


async def _ticks(watcher: WishlistWatcher, count: int) -> None:
    for _ in range(count):
        await watcher._tick()


def test_prices_appear_in_batches(tmp_path: Path) -> None:
    watcher, gateway = _watcher(tmp_path, FakeProvider(), 20)
    asyncio.run(_ticks(watcher, 3))
    sizes = [len(rendered) for rendered in gateway.rendered]
    assert sizes == [BATCH_SIZE, 2 * BATCH_SIZE, 20]


def test_games_are_not_requested_twice(tmp_path: Path) -> None:
    provider = FakeProvider()
    watcher, _ = _watcher(tmp_path, provider, 10)
    asyncio.run(_ticks(watcher, 4))
    assert sorted(provider.calls) == list(range(1, 11))


def test_outage_triggers_cooldown_then_recovers(tmp_path: Path) -> None:
    provider = FakeProvider(fail=True)
    watcher, gateway = _watcher(tmp_path, provider, 3)
    asyncio.run(_ticks(watcher, 1))
    assert watcher._resolving.retry.active
    assert gateway.rendered[-1] == set()
    provider.fail = False
    watcher._resolving.retry._until = None
    asyncio.run(_ticks(watcher, 1))
    assert gateway.rendered[-1] == {1, 2, 3}


def test_cache_respects_ttl(tmp_path: Path) -> None:
    clock, inner = FakeClock(), FakeProvider()
    store = SqliteQuoteStore(Database(tmp_path / "db.sqlite3"))
    provider = CachingProvider(inner, store, lambda: TTL, FixedMarket(), clock)
    game = GameRef(1, "G1")
    asyncio.run(provider.find(game))
    asyncio.run(provider.find(game))
    assert inner.calls == [1]
    clock.advance(TTL + timedelta(minutes=1))
    asyncio.run(provider.find(game))
    assert inner.calls == [1, 1]


def test_a_missing_offer_is_kept_longer_than_the_ttl(tmp_path: Path) -> None:
    clock, inner = FakeClock(), FakeProvider(miss=True)
    store = SqliteQuoteStore(Database(tmp_path / "db.sqlite3"))
    provider = CachingProvider(inner, store, lambda: TTL, FixedMarket(), clock)
    game = GameRef(1, "G1")
    asyncio.run(provider.find(game))
    clock.advance(TTL + timedelta(minutes=1))
    asyncio.run(provider.find(game))
    assert inner.calls == [1]
    clock.advance(timedelta(days=1))
    asyncio.run(provider.find(game))
    assert inner.calls == [1, 1]


def test_clicked_game_is_looked_up_again(tmp_path: Path) -> None:
    provider = FakeProvider()
    watcher, gateway = _watcher(tmp_path, provider, 3)
    asyncio.run(_ticks(watcher, 1))
    gateway.refresh_requests = [2]
    asyncio.run(_ticks(watcher, 1))
    assert sorted(provider.calls) == [1, 2, 2, 3]
