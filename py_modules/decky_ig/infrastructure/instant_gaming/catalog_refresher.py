import asyncio
import logging
from collections.abc import Callable
from datetime import datetime

from decky_ig.domain.errors import ProviderUnavailableError
from decky_ig.domain.models import CatalogEntry
from decky_ig.domain.ports import CatalogStore, ProductParser
from decky_ig.infrastructure.instant_gaming.sitemap import SitemapReader
from decky_ig.infrastructure.instant_gaming.slugs import SlugParser

LOG = logging.getLogger(__name__)


class CatalogRefresher:
    def __init__(
        self,
        reader: SitemapReader,
        store: CatalogStore,
        on_refresh: Callable[[], None],
        parser: ProductParser | None = None,
    ) -> None:
        self._reader = reader
        self._store = store
        self._on_refresh = on_refresh
        self._parser = parser or SlugParser()

    async def refresh(self, now: Callable[[], datetime]) -> bool:
        try:
            urls = await self._reader.page_urls()
        except ProviderUnavailableError:
            LOG.warning("catalog refresh failed", exc_info=True)
            return False
        entries = list(filter(None, map(self._parser.parse, urls)))
        if not entries:
            LOG.warning("catalog refresh found no product pages")
            return False
        await self._save(entries, now())
        return True

    async def _save(self, entries: list[CatalogEntry], stamp: datetime) -> None:
        await asyncio.to_thread(self._store.replace_all, entries, stamp)
        await asyncio.to_thread(self._on_refresh)
