import logging

from decky_ig.domain.market import DEFAULT_MARKET, Market
from decky_ig.domain.models import GameRef, PriceQuote
from decky_ig.domain.ports import MarketReader, NameResolver
from decky_ig.domain.title import bridge_key, candidate_keys
from decky_ig.infrastructure.instant_gaming.contracts import (
    ProductCatalog,
    TextSource,
)
from decky_ig.infrastructure.instant_gaming.extraction.quote_builder import (
    QuoteBuilder,
    default_quote_builder,
)
from decky_ig.infrastructure.instant_gaming.locale import localize

LOG = logging.getLogger(__name__)
NEAR_LOG_LIMIT = 4


class CatalogLookup:
    """Finds a product page from the wishlist title, then from the English name."""

    def __init__(
        self, catalog: ProductCatalog, names: NameResolver | None = None
    ) -> None:
        self._catalog = catalog
        self._names = names

    async def url_for(self, game: GameRef) -> str | None:
        url = await self._by_title(game.title)
        if url is not None or self._names is None:
            return url
        english = await self._names.english_name(game.app_id)
        if not english or english == game.title:
            return None
        return await self._by_title(english)

    async def _by_title(self, title: str) -> str | None:
        keys = candidate_keys(title)
        for key in keys:
            url = await self._catalog.find(key)
            if url is not None:
                return url
        return await self._bridged(title, keys[0]) if keys else None

    async def _bridged(self, title: str, key: str) -> str | None:
        near = await self._catalog.near(key)
        bridged = bridge_key(key, near)
        if bridged is not None:
            return await self._catalog.find(bridged)
        LOG.info("no catalog match for %r | near=%s", title, near[:NEAR_LOG_LIMIT])
        return None


class InstantGamingProvider:
    def __init__(
        self,
        catalog: ProductCatalog,
        fetcher: TextSource,
        builder: QuoteBuilder | None = None,
        names: NameResolver | None = None,
        market: MarketReader | None = None,
    ) -> None:
        self._market = market
        self._lookup = CatalogLookup(catalog, names)
        self._fetcher = fetcher
        self._builder = builder or default_quote_builder()

    async def find(self, game: GameRef) -> PriceQuote | None:
        url = await self._lookup.url_for(game)
        if url is None:
            return None
        market = await self._current()
        html = await self._fetcher.get_text(localize(url, market.language)) or ""
        return self._builder.build(url, html, market.currency)

    async def _current(self) -> Market:
        return DEFAULT_MARKET if self._market is None else await self._market.current()
