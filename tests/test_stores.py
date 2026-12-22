from datetime import UTC, datetime
from pathlib import Path
from typing import cast

import pytest

from decky_ig.domain.models import CacheEntry, CatalogEntry, PriceQuote
from decky_ig.domain.money import Money
from decky_ig.domain.settings import Settings, TtlHours
from decky_ig.infrastructure.json_settings import JsonSettingsStore
from decky_ig.infrastructure.sqlite.catalog_store import SqliteCatalogStore
from decky_ig.infrastructure.sqlite.database import Database
from decky_ig.infrastructure.sqlite.quote_store import SqliteQuoteStore

NOW = datetime(2026, 1, 1, tzinfo=UTC)


def test_quote_round_trip(tmp_path: Path) -> None:
    store = SqliteQuoteStore(Database(tmp_path / "db.sqlite3"))
    store.put(1, CacheEntry(PriceQuote("u", Money(1499, "EUR")), NOW, "EUR"))
    store.put(2, CacheEntry(None, NOW, "EUR"))
    assert store.get(1, "EUR") == CacheEntry(
        PriceQuote("u", Money(1499, "EUR")), NOW, "EUR"
    )
    assert store.get(2, "EUR") == CacheEntry(None, NOW, "EUR")
    store.clear()
    assert store.get(1, "EUR") is None


def test_out_of_stock_flag_survives_the_store(tmp_path: Path) -> None:
    store = SqliteQuoteStore(Database(tmp_path / "db.sqlite3"))
    store.put(
        1, CacheEntry(PriceQuote("u", Money(0, "EUR"), in_stock=False), NOW, "EUR")
    )
    assert store.get(1, "EUR") == CacheEntry(
        PriceQuote("u", Money(0, "EUR"), in_stock=False), NOW, "EUR"
    )


def test_catalog_prefers_lowest_rank(tmp_path: Path) -> None:
    store = SqliteCatalogStore(Database(tmp_path / "db.sqlite3"), 1)
    assert store.refreshed_at() is None
    entries = [CatalogEntry("game", "row", 1), CatalogEntry("game", "eu", 0)]
    store.replace_all(entries, NOW)
    assert store.find("game") == "eu"
    assert store.find("missing") is None
    assert store.refreshed_at() == NOW


def test_catalog_from_an_older_format_is_stale(tmp_path: Path) -> None:
    database = Database(tmp_path / "db.sqlite3")
    SqliteCatalogStore(database, 1).replace_all([CatalogEntry("game", "u", 0)], NOW)
    assert SqliteCatalogStore(database, 1).refreshed_at() == NOW
    assert SqliteCatalogStore(database, 2).refreshed_at() is None


def test_settings_persist(tmp_path: Path) -> None:
    store = JsonSettingsStore(tmp_path / "s.json")
    assert store.load() == Settings()
    store.save(Settings(enabled=False, ttl_hours=TtlHours.DAY))
    assert store.load() == Settings(enabled=False, ttl_hours=TtlHours.DAY)


def test_settings_from_an_older_version_keep_their_values(tmp_path: Path) -> None:
    path = tmp_path / "s.json"
    path.write_text('{"enabled": false, "ttl_hours": 24, "language": "fr"}')
    assert JsonSettingsStore(path).load() == Settings(
        enabled=False, ttl_hours=TtlHours.DAY
    )


def test_settings_reject_unknown_values() -> None:
    with pytest.raises(ValueError, match="ttl_hours"):
        Settings(ttl_hours=cast(TtlHours, 5))


def test_quotes_stored_by_another_format_are_dropped(tmp_path: Path) -> None:
    database = Database(tmp_path / "db.sqlite3")
    first = SqliteQuoteStore(database, 1)
    first.prepare()
    first.put(1, CacheEntry(PriceQuote("u", Money(1499, "EUR")), NOW, "EUR"))
    assert first.get(1, "EUR") is not None
    second = SqliteQuoteStore(database, 2)
    second.prepare()
    assert second.get(1, "EUR") is None


def test_misses_of_another_release_are_forgotten_but_offers_stay(
    tmp_path: Path,
) -> None:
    store = SqliteQuoteStore(Database(tmp_path / "db.sqlite3"))
    store.prepare()
    store.forget_misses("1.3.0")
    store.put(1, CacheEntry(None, NOW, "EUR"))
    store.put(2, CacheEntry(PriceQuote("u", Money(1499, "EUR")), NOW, "EUR"))
    store.forget_misses("1.3.0")
    assert store.get(1, "EUR") is not None
    store.forget_misses("1.3.1")
    assert store.get(1, "EUR") is None
    assert store.get(2, "EUR") is not None
