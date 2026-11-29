import asyncio
from collections.abc import Callable
from datetime import datetime, timedelta

from decky_ig.domain.clock import utc_now
from decky_ig.domain.cooldown import Cooldown
from decky_ig.domain.errors import ProviderUnavailableError
from decky_ig.domain.ports import CatalogStore
from decky_ig.infrastructure.instant_gaming.catalog_refresher import CatalogRefresher
from decky_ig.infrastructure.instant_gaming.sitemap import SitemapReader

RETRY_DELAY = timedelta(minutes=15)


class SitemapCatalog:
    def __init__(
        self,
        reader: SitemapReader,
        store: CatalogStore,
        max_age: timedelta,
        clock: Callable[[], datetime] = utc_now,
        on_refresh: Callable[[], None] = lambda: None,
    ) -> None:
        self._refresher = CatalogRefresher(reader, store, on_refresh)
        self._store = store
        self._max_age = max_age
        self._clock = clock
        self._lock = asyncio.Lock()
        self._retry = Cooldown(clock, RETRY_DELAY)

    async def find(self, name_key: str) -> str | None:
        async with self._lock:
            if not self._retry.active and await self._is_stale():
                await self._refresh()
            await self._require_data()
        return await asyncio.to_thread(self._store.find, name_key)

    async def near(self, name_key: str) -> list[str]:
        return await asyncio.to_thread(self._store.near, name_key)

    async def _is_stale(self) -> bool:
        stamp = await asyncio.to_thread(self._store.refreshed_at)
        return stamp is None or self._clock() - stamp >= self._max_age

    async def _refresh(self) -> None:
        if not await self._refresher.refresh(self._clock):
            self._retry.start()

    async def _require_data(self) -> None:
        if await asyncio.to_thread(self._store.refreshed_at) is None:
            message = "catalog not loaded"
            raise ProviderUnavailableError(message)
