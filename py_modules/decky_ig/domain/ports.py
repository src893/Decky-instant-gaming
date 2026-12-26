from collections.abc import Sequence
from datetime import datetime
from typing import Protocol

from decky_ig.domain.locale import Section, Texts
from decky_ig.domain.market import Currency, Market, SteamLanguage, SteamLocale
from decky_ig.domain.models import (
    CacheEntry,
    CatalogEntry,
    GameRef,
    NameEntry,
    Offers,
    PriceQuote,
)
from decky_ig.domain.settings import Settings


class EventPublisher(Protocol):
    def publish(self, event: object) -> None: ...


class PriceProvider(Protocol):
    async def find(self, game: GameRef) -> PriceQuote | None: ...


class NameResolver(Protocol):
    async def english_name(self, app_id: int) -> str | None: ...


class BatchNameSource(Protocol):
    async def english_names(self, app_ids: Sequence[int]) -> dict[int, str | None]: ...


class NameWarmer(Protocol):
    async def prefetch(self, app_ids: Sequence[int]) -> None: ...


class MarketSource(Protocol):
    async def read(self) -> SteamLocale | None: ...


class CountryCurrencies(Protocol):
    async def currency_of(self, country: str) -> str | None: ...


class AccountCurrencySource(Protocol):
    async def read(self) -> str | None: ...

    async def is_open(self) -> bool: ...


class AccountSession(Protocol):
    async def code(self) -> Currency | None: ...

    async def refresh(self) -> Currency | None: ...

    async def is_open(self) -> bool: ...


class MarketReader(Protocol):
    async def current(self) -> Market: ...


class NameStore(Protocol):
    def get(self, app_id: int) -> NameEntry | None: ...

    def put(self, app_id: int, entry: NameEntry) -> None: ...


class QuoteStore(Protocol):
    def get(self, app_id: int, market: str) -> CacheEntry | None: ...

    def put(self, app_id: int, entry: CacheEntry) -> None: ...

    def delete(self, app_id: int) -> None: ...

    def clear(self) -> None: ...


class CatalogStore(Protocol):
    def find(self, name_key: str) -> str | None: ...

    def near(self, name_key: str) -> list[str]: ...

    def refreshed_at(self) -> datetime | None: ...

    def replace_all(
        self, entries: list[CatalogEntry], refreshed_at: datetime
    ) -> None: ...


class ProductParser(Protocol):
    def parse(self, url: str) -> CatalogEntry | None: ...


class SettingsStore(Protocol):
    def load(self) -> Settings: ...

    def save(self, settings: Settings) -> None: ...


class WishlistReader(Protocol):
    async def read_games(self) -> list[GameRef] | None: ...

    async def read_all_games(self) -> list[GameRef] | None: ...


class BadgeRenderer(Protocol):
    async def render(self, quotes: Offers) -> None: ...


class RefreshInbox(Protocol):
    async def take_refresh_requests(self) -> list[int]: ...


class LayoutInspector(Protocol):
    async def dump_price_block(self) -> str: ...


class WishlistGateway(
    WishlistReader, BadgeRenderer, RefreshInbox, LayoutInspector, Protocol
):
    pass


class LogControl(Protocol):
    def reset(self) -> None: ...


class MessageCatalog(Protocol):
    def section(self, language: SteamLanguage, section: Section) -> Texts: ...
