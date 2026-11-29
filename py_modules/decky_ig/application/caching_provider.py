import asyncio
from collections.abc import Callable
from datetime import datetime, timedelta

from decky_ig.domain.clock import utc_now
from decky_ig.domain.models import CacheEntry, GameRef, PriceQuote
from decky_ig.domain.ports import PriceProvider, QuoteStore


class CachingProvider:
    def __init__(
        self,
        inner: PriceProvider,
        store: QuoteStore,
        ttl: Callable[[], timedelta],
        clock: Callable[[], datetime] = utc_now,
    ) -> None:
        self._inner = inner
        self._store = store
        self._ttl = ttl
        self._clock = clock

    async def find(self, game: GameRef) -> PriceQuote | None:
        entry = await asyncio.to_thread(self._store.get, game.app_id)
        if entry is not None and self._is_fresh(entry):
            return entry.quote
        quote = await self._inner.find(game)
        fresh = CacheEntry(quote, self._clock())
        await asyncio.to_thread(self._store.put, game.app_id, fresh)
        return quote

    def _is_fresh(self, entry: CacheEntry) -> bool:
        return self._clock() - entry.fetched_at < self._ttl()
