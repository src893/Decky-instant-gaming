"""Every adapter of a storage port must behave like its in-memory reference."""

from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

import pytest
from tests.memory_stores import (
    MemoryCatalog,
    MemoryNames,
    MemoryQuotes,
    MemorySettings,
)

from decky_ig.domain.models import CacheEntry, CatalogEntry, NameEntry, PriceQuote
from decky_ig.domain.money import Money
from decky_ig.domain.ports import CatalogStore, NameStore, QuoteStore, SettingsStore
from decky_ig.domain.settings import Settings, TtlHours
from decky_ig.infrastructure.json_settings import JsonSettingsStore
from decky_ig.infrastructure.sqlite.catalog_store import SqliteCatalogStore
from decky_ig.infrastructure.sqlite.database import Database
from decky_ig.infrastructure.sqlite.name_store import SqliteNameStore
from decky_ig.infrastructure.sqlite.quote_store import SqliteQuoteStore

NOW = datetime(2026, 1, 1, tzinfo=UTC)
QUOTE = PriceQuote("https://example.test/1", Money(1499, "EUR"), in_stock=True)


@pytest.fixture(params=["memory", "sqlite"])
def quotes(request: pytest.FixtureRequest, tmp_path: Path) -> QuoteStore:
    if request.param == "memory":
        return MemoryQuotes()
    return SqliteQuoteStore(Database(tmp_path / "db.sqlite3"))


@pytest.fixture(params=["memory", "sqlite"])
def names(request: pytest.FixtureRequest, tmp_path: Path) -> NameStore:
    if request.param == "memory":
        return MemoryNames()
    return SqliteNameStore(Database(tmp_path / "db.sqlite3"))


@pytest.fixture(params=["memory", "sqlite"])
def catalog(request: pytest.FixtureRequest, tmp_path: Path) -> CatalogStore:
    if request.param == "memory":
        return MemoryCatalog()
    return SqliteCatalogStore(Database(tmp_path / "db.sqlite3"), 1)


@pytest.fixture(params=["memory", "json"])
def settings(request: pytest.FixtureRequest, tmp_path: Path) -> SettingsStore:
    if request.param == "memory":
        return MemorySettings()
    return JsonSettingsStore(tmp_path / "settings.json")


def test_quotes_round_trip_including_negative_entries(quotes: QuoteStore) -> None:
    assert quotes.get(1, "EUR") is None
    quotes.put(1, CacheEntry(QUOTE, NOW, "EUR"))
    quotes.put(2, CacheEntry(None, NOW, "EUR"))
    assert quotes.get(1, "EUR") == CacheEntry(QUOTE, NOW, "EUR")
    assert quotes.get(2, "EUR") == CacheEntry(None, NOW, "EUR")


def test_quotes_put_overwrites_and_delete_is_idempotent(quotes: QuoteStore) -> None:
    quotes.put(1, CacheEntry(QUOTE, NOW, "EUR"))
    quotes.put(1, CacheEntry(None, NOW, "EUR"))
    assert quotes.get(1, "EUR") == CacheEntry(None, NOW, "EUR")
    quotes.delete(1)
    quotes.delete(1)
    assert quotes.get(1, "EUR") is None


def test_quotes_clear_forgets_everything(quotes: QuoteStore) -> None:
    quotes.put(1, CacheEntry(QUOTE, NOW, "EUR"))
    quotes.put(2, CacheEntry(QUOTE, NOW, "EUR"))
    quotes.clear()
    assert (quotes.get(1, "EUR"), quotes.get(2, "EUR")) == (None, None)


def test_names_round_trip_hits_and_misses(names: NameStore) -> None:
    assert names.get(1) is None
    names.put(1, NameEntry("Half-Life", NOW))
    names.put(2, NameEntry(None, NOW))
    assert names.get(1) == NameEntry("Half-Life", NOW)
    assert names.get(2) == NameEntry(None, NOW)


def _entries() -> list[CatalogEntry]:
    return [
        CatalogEntry("alpha", "https://example.test/worse", 5),
        CatalogEntry("alpha", "https://example.test/best", 1),
        CatalogEntry("alphabet", "https://example.test/abc", 0),
        CatalogEntry("beta", "https://example.test/beta", 0),
    ]


def test_catalog_is_empty_before_the_first_refresh(catalog: CatalogStore) -> None:
    assert catalog.refreshed_at() is None
    assert catalog.find("alpha") is None


def test_catalog_prefers_the_lowest_rank(catalog: CatalogStore) -> None:
    catalog.replace_all(_entries(), NOW)
    assert catalog.find("alpha") == "https://example.test/best"
    assert catalog.find("gamma") is None
    assert catalog.refreshed_at() == NOW


def test_catalog_near_shares_a_prefix(catalog: CatalogStore) -> None:
    catalog.replace_all(_entries(), NOW)
    assert sorted(catalog.near("alpha")) == ["alpha", "alphabet"]


def test_catalog_replace_all_drops_the_previous_entries(catalog: CatalogStore) -> None:
    catalog.replace_all(_entries(), NOW)
    catalog.replace_all([CatalogEntry("gamma", "https://example.test/g", 0)], NOW)
    assert catalog.find("alpha") is None
    assert catalog.find("gamma") == "https://example.test/g"


SAVED: list[Callable[[], Settings]] = [
    lambda: Settings(enabled=False),
    lambda: Settings(ttl_hours=TtlHours.WEEK),
]


def test_settings_default_then_round_trip(settings: SettingsStore) -> None:
    assert settings.load() == Settings()
    for build in SAVED:
        settings.save(build())
        assert settings.load() == build()
