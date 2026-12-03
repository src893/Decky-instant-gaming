import asyncio
from pathlib import Path

from tests.fakes import FakeGateway, FakeProvider, make_board

from decky_ig.application.quote_service import QuoteService
from decky_ig.application.resolver import BatchResolver
from decky_ig.application.scanner import WishlistScanner
from decky_ig.application.settings_service import SettingsService
from decky_ig.domain.models import GameRef
from decky_ig.infrastructure.json_settings import JsonSettingsStore


def _scanner(tmp_path: Path, count: int) -> tuple[WishlistScanner, FakeGateway]:
    games = [GameRef(i, f"G{i}") for i in range(1, count + 1)]
    gateway = FakeGateway(games)
    settings = SettingsService(JsonSettingsStore(tmp_path / "s.json"))
    resolver = BatchResolver(QuoteService(FakeProvider()), make_board(settings))
    return WishlistScanner(gateway, resolver, settings), gateway


def test_scan_resolves_every_game_then_renders_once(tmp_path: Path) -> None:
    scanner, gateway = _scanner(tmp_path, 20)
    report = asyncio.run(scanner.scan())
    assert (report.total, report.matched) == (20, 20)
    assert gateway.rendered == [set(range(1, 21))]


def test_scan_of_an_empty_wishlist_renders_nothing(tmp_path: Path) -> None:
    scanner, gateway = _scanner(tmp_path, 0)
    assert asyncio.run(scanner.scan()).total == 0
    assert gateway.rendered == []
