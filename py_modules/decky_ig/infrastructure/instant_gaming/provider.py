import logging

from decky_ig.domain.models import GameRef, PriceQuote
from decky_ig.domain.title import bridge_key, candidate_keys
from decky_ig.infrastructure.instant_gaming.catalog import SitemapCatalog
from decky_ig.infrastructure.instant_gaming.fetcher import HttpFetcher
from decky_ig.infrastructure.instant_gaming.price_parser import (
    Availability,
    is_out_of_stock,
    listed_availability,
    parse_price_cents,
    price_candidates,
    price_hints,
    stock_hints,
    stock_signals,
    structured_data,
)

LOG = logging.getLogger(__name__)
NEAR_LOG_LIMIT = 4


class QuoteBuilder:
    def build(self, url: str, html: str) -> PriceQuote | None:
        parsed = parse_price_cents(html)
        sold_out = self._sold_out(html, parsed)
        if not sold_out and not parsed:
            self._log_missing_price(url, html)
            return None
        self._log_matched(url, html, parsed or 0, sold_out=sold_out)
        return PriceQuote(url, parsed or 0, not sold_out)

    @staticmethod
    def _sold_out(html: str, parsed: int | None) -> bool:
        match listed_availability(html):
            case Availability.IN_STOCK:
                return False
            case Availability.SOLD_OUT:
                return True
            case _:
                return parsed == 0 or is_out_of_stock(html)

    @staticmethod
    def _log_missing_price(url: str, html: str) -> None:
        LOG.info(
            "no price at %s | hints=%s | stock=%s | json-ld=%s",
            url,
            price_hints(html),
            stock_hints(html),
            structured_data(html),
        )

    @staticmethod
    def _log_matched(url: str, html: str, cents: int, *, sold_out: bool) -> None:
        LOG.info(
            "matched %s | cents=%d | sold_out=%s | %s | signals=%s",
            url,
            cents,
            sold_out,
            price_candidates(html),
            stock_signals(html),
        )


class CatalogLookup:
    def __init__(self, catalog: SitemapCatalog) -> None:
        self._catalog = catalog

    async def url_for(self, game: GameRef) -> str | None:
        keys = candidate_keys(game.title)
        for key in keys:
            url = await self._catalog.find(key)
            if url is not None:
                return url
        return await self._bridged(game, keys[0])

    async def _bridged(self, game: GameRef, key: str) -> str | None:
        near = await self._catalog.near(key)
        bridged = bridge_key(key, near)
        if bridged is not None:
            return await self._catalog.find(bridged)
        LOG.info("no catalog match for %r | near=%s", game.title, near[:NEAR_LOG_LIMIT])
        return None


class InstantGamingProvider:
    def __init__(
        self,
        catalog: SitemapCatalog,
        fetcher: HttpFetcher,
        builder: QuoteBuilder | None = None,
    ) -> None:
        self._lookup = CatalogLookup(catalog)
        self._fetcher = fetcher
        self._builder = builder or QuoteBuilder()

    async def find(self, game: GameRef) -> PriceQuote | None:
        url = await self._lookup.url_for(game)
        if url is None:
            return None
        return self._builder.build(url, await self._fetcher.get_text(url) or "")
