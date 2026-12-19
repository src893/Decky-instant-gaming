import sqlite3
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from decky_ig.domain.models import CacheEntry, PriceQuote
from decky_ig.domain.money import Money
from decky_ig.infrastructure.sqlite.database import Database
from decky_ig.infrastructure.sqlite.quote_store import SqliteQuoteStore
from decky_ig.infrastructure.sqlite.schema import APP_NAMES, FIRST

NOW = datetime(2026, 1, 1, tzinfo=UTC)


def test_money_rejects_negative_amounts() -> None:
    with pytest.raises(ValueError, match="negative"):
        Money(-1, "EUR")


def test_money_formats_known_and_unknown_currencies() -> None:
    assert Money(1999, "EUR").format() == "19,99€"
    assert Money(5, "USD").format() == "$0.05"
    assert Money(1234, "GBP").format() == "£12.34"
    assert Money(1234, "PLN").format() == "12,34 PLN"


@given(st.integers(min_value=0, max_value=10_000_000))
def test_money_format_round_trips_the_amount(cents: int) -> None:
    units, _, decimals = Money(cents, "EUR").format().removesuffix("€").partition(",")
    assert int(units) * 100 + int(decimals) == cents


def _legacy_database(path: Path) -> None:
    with closing(sqlite3.connect(path)) as connection:
        connection.executescript(FIRST)
        connection.executescript(APP_NAMES)
        connection.execute(
            "INSERT INTO price_quotes VALUES (1, 'u', 500, 1, ?)", (NOW.isoformat(),)
        )
        connection.commit()


def test_older_databases_default_to_euro(tmp_path: Path) -> None:
    _legacy_database(tmp_path / "db.sqlite3")
    entry = SqliteQuoteStore(Database(tmp_path / "db.sqlite3")).get(1, "EUR")
    assert entry is not None
    assert entry.quote == PriceQuote("u", Money(500, "EUR"))


def test_the_currency_is_stored(tmp_path: Path) -> None:
    store = SqliteQuoteStore(Database(tmp_path / "db.sqlite3"))
    store.put(2, CacheEntry(PriceQuote("v", Money(700, "USD")), NOW, "EUR"))
    entry = store.get(2, "EUR")
    assert entry is not None
    assert entry.quote == PriceQuote("v", Money(700, "USD"))
