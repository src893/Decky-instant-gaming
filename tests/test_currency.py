import asyncio
import sqlite3
from contextlib import closing
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from typing import cast

import pytest
from tests.memory_stores import MemoryQuotes

from decky_ig.application.caching_provider import CachingProvider
from decky_ig.domain.currency import convert
from decky_ig.domain.market import Market
from decky_ig.domain.models import CacheEntry, GameRef, PriceQuote
from decky_ig.domain.money import Money
from decky_ig.domain.ports import PriceProvider
from decky_ig.infrastructure.instant_gaming.extraction.currency import (
    PageConverter,
    page_currency,
    page_rates,
)
from decky_ig.infrastructure.instant_gaming.extraction.quote_builder import (
    default_quote_builder,
)
from decky_ig.infrastructure.sqlite.database import Database
from decky_ig.infrastructure.sqlite.quote_store import SqliteQuoteStore
from decky_ig.infrastructure.sqlite.schema import APP_NAMES, FIRST, QUOTE_CURRENCY

NOW = datetime(2026, 1, 1, tzinfo=UTC)
RATES = {"EUR": Decimal(1), "USD": Decimal("1.07"), "GBP": Decimal("0.84")}


def _page(currency: str = "EUR", price: str = "10.00") -> str:
    table = (
        '{"EUR":{"tx":"1.000000000"},"USD":{"tx":"1.070434581"},'
        '"GBP":{"tx":"0.838668420"},"BAD":{"tx":"x"},"ZERO":{"tx":"0"},"NOPE":1}'
    )
    return (
        f'<meta itemprop="priceCurrency" content="{currency}" />'
        f'<meta itemprop="price" content="{price}" />'
        f"<script>window.currencies = {table}; window.other = 1;</script>"
    )


def test_convert_applies_the_ratio_of_the_two_rates() -> None:
    assert convert(Money(1000), "USD", RATES) == Money(1070, "USD")
    assert convert(Money(1070, "USD"), "EUR", RATES) == Money(1000, "EUR")


def test_convert_rounds_half_up_to_the_cent() -> None:
    assert convert(Money(1), "GBP", RATES) == Money(1, "GBP")
    assert convert(Money(3), "GBP", RATES) == Money(3, "GBP")


def test_convert_keeps_an_amount_it_cannot_convert() -> None:
    assert convert(Money(500), "EUR", RATES) == Money(500)
    assert convert(Money(500), "JPY", RATES) == Money(500, "EUR")
    assert convert(Money(500, "JPY"), "EUR", RATES) == Money(500, "JPY")


def test_page_currency_defaults_to_euro() -> None:
    assert page_currency(_page("USD")) == "USD"
    assert page_currency("<html></html>") == "EUR"


def test_page_rates_keeps_only_valid_positive_rates() -> None:
    assert page_rates(_page()) == {
        "EUR": Decimal("1.000000000"),
        "USD": Decimal("1.070434581"),
        "GBP": Decimal("0.838668420"),
    }


@pytest.mark.parametrize(
    "html", ["", "window.currencies = {oops", "window.currencies = 3"]
)
def test_page_rates_is_empty_when_the_table_is_unreadable(html: str) -> None:
    assert page_rates(html) == {}


def test_the_page_converter_uses_the_page_rates() -> None:
    assert PageConverter().to(_page(), 1000, "USD") == Money(1070, "USD")
    assert PageConverter().to(_page("USD"), 1070, "EUR") == Money(1000, "EUR")


def test_the_builder_prices_in_the_requested_currency() -> None:
    quote = default_quote_builder().build("u", _page(), "GBP")
    assert quote is not None
    assert quote.price == Money(839, "GBP")
    assert default_quote_builder().build("u", _page(), "EUR") == PriceQuote(
        "u", Money(1000)
    )


class FixedMarket:
    def __init__(self, currency: str) -> None:
        self.currency = currency

    async def current(self) -> Market:
        return Market("fr", "FR", self.currency)


class Inner:
    def __init__(self) -> None:
        self.calls = 0

    async def find(self, game: GameRef) -> PriceQuote | None:
        self.calls += 1
        return PriceQuote(f"u{game.app_id}", Money(100))


def _provider(
    inner: Inner, store: MemoryQuotes, market: FixedMarket
) -> CachingProvider:
    return CachingProvider(
        cast(PriceProvider, inner), store, lambda: timedelta(hours=1), market=market
    )


def test_quotes_are_cached_per_currency() -> None:
    inner, store, market = Inner(), MemoryQuotes(), FixedMarket("EUR")
    provider, game = _provider(inner, store, market), GameRef(1, "A")
    asyncio.run(provider.find(game))
    asyncio.run(provider.find(game))
    assert inner.calls == 1
    market.currency = "USD"
    asyncio.run(provider.find(game))
    assert inner.calls == 2
    assert store.get(1, "EUR") is not None
    assert store.get(1, "USD") is not None


def test_the_store_keeps_one_row_per_game_and_currency(tmp_path: Path) -> None:
    store = SqliteQuoteStore(Database(tmp_path / "db.sqlite3"))
    store.put(1, CacheEntry(PriceQuote("u", Money(500)), NOW, "EUR"))
    store.put(1, CacheEntry(PriceQuote("u", Money(540, "USD")), NOW, "USD"))
    store.put(1, CacheEntry(None, NOW, "GBP"))
    assert store.get(1, "USD") == CacheEntry(
        PriceQuote("u", Money(540, "USD")), NOW, "USD"
    )
    assert store.get(1, "GBP") == CacheEntry(None, NOW, "GBP")
    assert store.get(1, "CAD") is None
    store.delete(1)
    assert store.get(1, "EUR") is None
    assert store.get(1, "USD") is None


@pytest.mark.parametrize("upto", [1, 2, 3])
def test_migration_4_keeps_the_quotes_of_every_older_schema(
    tmp_path: Path, upto: int
) -> None:
    path = tmp_path / "db.sqlite3"
    with closing(sqlite3.connect(path)) as connection:
        for script in (FIRST, APP_NAMES, QUOTE_CURRENCY)[:upto]:
            connection.executescript(script)
        connection.execute(
            "INSERT INTO price_quotes (app_id, url, price_cents, in_stock, fetched_at)"
            " VALUES (1, 'u', 500, 1, ?)",
            (NOW.isoformat(),),
        )
        connection.commit()
    entry = SqliteQuoteStore(Database(path)).get(1, "EUR")
    assert entry == CacheEntry(PriceQuote("u", Money(500)), NOW, "EUR")
