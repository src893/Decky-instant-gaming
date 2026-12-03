from collections.abc import Callable
from datetime import datetime, timedelta

from decky_ig.application.read_through import ReadThroughCache
from decky_ig.domain.clock import utc_now
from decky_ig.domain.models import CacheEntry, GameRef, PriceQuote
from decky_ig.domain.ports import PriceProvider, QuoteStore


class CachingProvider(ReadThroughCache[GameRef, PriceQuote | None, CacheEntry]):
    """Decorator: serves fresh quotes from the store, tolerating a failing store."""

    label = "quote cache"

    def __init__(
        self,
        inner: PriceProvider,
        store: QuoteStore,
        ttl: Callable[[], timedelta],
        clock: Callable[[], datetime] = utc_now,
    ) -> None:
        super().__init__(clock)
        self._inner = inner
        self._store = store
        self._ttl = ttl

    async def find(self, game: GameRef) -> PriceQuote | None:
        return await self.get(game)

    def _read(self, key: GameRef) -> CacheEntry | None:
        return self._store.get(key.app_id)

    def _write(self, key: GameRef, entry: CacheEntry) -> None:
        self._store.put(key.app_id, entry)

    async def _load(self, key: GameRef) -> PriceQuote | None:
        return await self._inner.find(key)

    def _wrap(self, value: PriceQuote | None, stamp: datetime) -> CacheEntry:
        return CacheEntry(value, stamp)

    def _value_of(self, entry: CacheEntry) -> PriceQuote | None:
        return entry.quote

    def _is_fresh(self, entry: CacheEntry) -> bool:
        return self._clock() - entry.fetched_at < self._ttl()
