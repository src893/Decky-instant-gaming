from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime

from decky_ig.domain.money import Money


@dataclass(frozen=True, slots=True)
class GameRef:
    app_id: int
    title: str


@dataclass(frozen=True, slots=True)
class PriceQuote:
    url: str
    price: Money
    in_stock: bool = True


# Per game: its quote, or None when Instant Gaming has no offer for it.
Offers = Mapping[int, PriceQuote | None]


@dataclass(frozen=True, slots=True)
class PricedGame:
    """A game and the currency its price is wanted in: what a quote is cached by."""

    game: GameRef
    currency: str


@dataclass(frozen=True, slots=True)
class CacheEntry:
    quote: PriceQuote | None
    fetched_at: datetime
    market: str  # currency the price was asked in


@dataclass(frozen=True, slots=True)
class NameEntry:
    name: str | None
    fetched_at: datetime


@dataclass(frozen=True, slots=True)
class CatalogEntry:
    name_key: str
    url: str
    rank: int


@dataclass(frozen=True, slots=True)
class Outcome:
    app_id: int
    quote: PriceQuote | None
