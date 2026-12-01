import logging

from decky_ig.domain.models import GameRef, PriceQuote
from decky_ig.domain.title import bridge_key, candidate_keys
from decky_ig.infrastructure.instant_gaming.catalog import SitemapCatalog
from decky_ig.infrastructure.instant_gaming.extraction.quote_builder import (
    QuoteBuilder,
    default_quote_builder,
)
from decky_ig.infrastructure.instant_gaming.fetcher import HttpFetcher

LOG = logging.getLogger(__name__)
NEAR_LOG_LIMIT = 4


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
        self._builder = builder or default_quote_builder()

    async def find(self, game: GameRef) -> PriceQuote | None:
        url = await self._lookup.url_for(game)
        if url is None:
            return None
        return self._builder.build(url, await self._fetcher.get_text(url) or "")
