import asyncio
import logging
from datetime import timedelta
from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast

import aiohttp
import pytest
from tests.fakes import FakeClock, FixedMarket
from tests.fakes_http import FakeCefHttp, FakeSocket

from decky_ig.application.caching_provider import CachingProvider
from decky_ig.application.polling import PollingLoop
from decky_ig.application.price_board import PriceBoard
from decky_ig.domain.errors import StorageError
from decky_ig.domain.models import CacheEntry, GameRef, PriceQuote
from decky_ig.domain.money import Money
from decky_ig.domain.ports import QuoteStore
from decky_ig.domain.settings import Settings, TtlHours
from decky_ig.domain.title import candidate_keys
from decky_ig.entrypoint import PluginApi
from decky_ig.infrastructure.cef.client import CefClient, CefScriptError, CefTab
from decky_ig.infrastructure.cef.rows import to_games
from decky_ig.infrastructure.http_session import LazySession
from decky_ig.infrastructure.instant_gaming.extraction.price import (
    JsonLdPriceExtractor,
    default_price_chain,
)
from decky_ig.infrastructure.instant_gaming.ranking import Launcher, RegionRank, rank_of
from decky_ig.infrastructure.json_settings import JsonSettingsStore
from decky_ig.infrastructure.plugin_log import PluginLog

TAB = CefTab("https://store.steampowered.com/wishlist/x", "ws://x")
HOUR = timedelta(hours=1)


@pytest.mark.parametrize(
    "content", ["[]", "42", "null", '"text"', "{broken", '{"ttl_hours": 5}']
)
def test_unreadable_settings_fall_back_to_defaults(
    tmp_path: Path, content: str
) -> None:
    path = tmp_path / "s.json"
    path.write_text(content)
    assert JsonSettingsStore(path).load() == Settings()


def test_boolean_is_not_a_valid_ttl() -> None:
    with pytest.raises(ValueError, match="ttl_hours"):
        Settings(ttl_hours=cast(TtlHours, True))  # noqa: FBT003


def test_settings_fall_back_to_the_legacy_file_until_saved(tmp_path: Path) -> None:
    legacy = tmp_path / "old" / "settings.json"
    legacy.parent.mkdir()
    legacy.write_text('{"enabled": false, "language": "fr"}')
    store = JsonSettingsStore(tmp_path / "new" / "settings.json", legacy)
    assert store.load().enabled is False
    store.save(Settings(enabled=True))
    assert store.load().enabled is True


def test_rows_are_validated_and_deduplicated() -> None:
    rows = [
        {"appId": "x", "title": "bad id"},
        {"title": "no id"},
        "not a row",
        {"appId": 1, "title": "A"},
        {"appId": 1, "title": "A again"},
    ]
    assert [g.title for g in to_games(rows)] == ["A again"]


def test_a_protocol_error_reply_becomes_a_script_error() -> None:
    reply = {"id": 1, "error": {"message": "no such target"}}
    http = FakeCefHttp({}, FakeSocket([reply]))
    client = CefClient(LazySession(lambda: cast(aiohttp.ClientSession, http)), "b")
    with pytest.raises(CefScriptError, match="no such target"):
        asyncio.run(client.evaluate(TAB, "1"))


def _board(clock: FakeClock) -> PriceBoard:
    return PriceBoard(clock, lambda: HOUR)


def test_board_asks_again_once_the_ttl_has_elapsed() -> None:
    clock, games = FakeClock(), [GameRef(1, "A")]
    board = _board(clock)
    board.record({1: PriceQuote("u", Money(100, "EUR"))})
    assert board.pending(games) == []
    clock.advance(HOUR)
    assert board.pending(games) == games
    assert 1 in board.visible(games)


def test_board_marks_a_game_whose_offer_disappeared_upstream() -> None:
    board, games = _board(FakeClock()), [GameRef(1, "A")]
    board.record({1: PriceQuote("u", Money(100, "EUR"))})
    board.record({1: None})
    assert board.visible(games) == {1: None}


def test_polling_logs_a_failure_streak_only_once(
    caplog: pytest.LogCaptureFixture,
) -> None:
    outcomes = iter([False, False, True, False])

    async def action() -> None:
        if not next(outcomes):
            raise OSError

    loop = PollingLoop(action, 0)
    with caplog.at_level(logging.DEBUG):
        for _ in range(4):
            asyncio.run(loop._safely())
    errors = [r for r in caplog.records if r.levelno == logging.ERROR]
    assert len(errors) == 2


class BrokenStore:
    def get(self, _app_id: int, _market: str = "EUR") -> CacheEntry | None:
        raise StorageError

    def put(self, _app_id: int, _entry: CacheEntry) -> None:
        raise StorageError


class Inner:
    async def find(self, _game: GameRef) -> PriceQuote | None:
        return PriceQuote("u", Money(1, "EUR"))


def test_a_failing_quote_cache_only_costs_a_refetch() -> None:
    provider = CachingProvider(
        Inner(), cast(QuoteStore, BrokenStore()), lambda: HOUR, FixedMarket()
    )
    assert asyncio.run(provider.find(GameRef(1, "A"))) == PriceQuote(
        "u", Money(1, "EUR")
    )


class Boom:
    def __init__(self, *_args: object) -> None:
        raise OSError


def _failing_plugin(tmp_path: Path) -> PluginApi:
    folder = str(tmp_path)

    class Plugin(PluginApi):
        environment = SimpleNamespace(
            DECKY_PLUGIN_RUNTIME_DIR=folder,
            DECKY_PLUGIN_LOG_DIR=folder,
            DECKY_PLUGIN_SETTINGS_DIR=folder,
            DECKY_PLUGIN_VERSION="1",
        )
        builder = cast(Any, Boom)

    return Plugin()


def test_plugin_failing_to_start_logs_and_unloads_cleanly(tmp_path: Path) -> None:
    plugin = _failing_plugin(tmp_path)
    with pytest.raises(OSError):  # noqa: PT011
        asyncio.run(plugin._main())
    asyncio.run(plugin._unload())
    with pytest.raises(RuntimeError, match="not started"):
        asyncio.run(plugin.get_settings())


@pytest.mark.parametrize(
    ("title", "keys"),
    [
        ("Ведьмак 3: Дикая Охота", []),
        ("艾尔登法环", []),
        ("Ōkami HD", ["okamihd", "okamihdvr"]),
        ("Pokémon Légendes", ["pokemonlegendes", "pokemonlegendesvr"]),
        ("™", []),
    ],
)
def test_titles_that_cannot_be_matched_safely_give_no_key(
    title: str, keys: list[str]
) -> None:
    assert candidate_keys(title) == keys


def test_launcher_steps_outweigh_regions() -> None:
    worst_steam = rank_of(RegionRank.NO_REGION, Launcher.STEAM)
    best_other = rank_of(RegionRank.EUROPE_ONLY, Launcher.UBISOFT)
    assert worst_steam < best_other


LD = (
    '<script type="application/ld+json">{"@graph": [{"@type": "Product", '
    '"offers": [{"price": "%s"}]}]}</script>'
)


@pytest.mark.parametrize(
    ("price", "cents"), [("12.99", 1299), ("7", 700), ("0.5", 50), ("-3", None)]
)
def test_json_ld_price(price: str, cents: int | None) -> None:
    assert JsonLdPriceExtractor().extract(LD % price) == cents


def test_json_ld_ignores_broken_documents_and_falls_back_to_patterns() -> None:
    html = '<script type="application/ld+json">{oops</script>'
    html += 'itemprop="price" content="4,20"'
    assert JsonLdPriceExtractor().extract(html) is None
    assert default_price_chain().extract(html) == 420


def test_log_rotates_and_reset_removes_every_backup(tmp_path: Path) -> None:
    path = tmp_path / "plugin.log"
    log = PluginLog(path)
    (tmp_path / "plugin.log.1").write_text("old")
    log.reset()
    assert not (tmp_path / "plugin.log.1").exists()
    assert path.read_text() == ""
