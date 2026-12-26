from collections.abc import Callable
from datetime import datetime, timedelta

from decky_ig.application.policies import MISS_TTL
from decky_ig.application.read_through import ReadThroughCache
from decky_ig.domain.clock import utc_now
from decky_ig.domain.models import CacheEntry, GameRef, PricedGame, PriceQuote
from decky_ig.domain.ports import MarketReader, PriceProvider, QuoteStore


class CachingProvider(ReadThroughCache[PricedGame, PriceQuote | None, CacheEntry]):
    """Decorator: serves fresh quotes from the store, tolerating a failing store."""

    label = "quote cache"

    def __init__(
        self,
        inner: PriceProvider,
        store: QuoteStore,
        ttl: Callable[[], timedelta],
        market: MarketReader,
        clock: Callable[[], datetime] = utc_now,
    ) -> None:
        super().__init__(clock)
        self._inner = inner
        self._store = store
        self._ttl = ttl
        self._market = market

    async def find(self, game: GameRef) -> PriceQuote | None:
        currency = (await self._market.current()).currency
        return await self.get(PricedGame(game, currency))

    def _read(self, key: PricedGame) -> CacheEntry | None:
        return self._store.get(key.game.app_id, key.currency)

    def _write(self, key: PricedGame, entry: CacheEntry) -> None:
        self._store.put(key.game.app_id, entry)

    async def _load(self, key: PricedGame) -> PriceQuote | None:
        return await self._inner.find(key.game)

    def _wrap(
        self, key: PricedGame, value: PriceQuote | None, stamp: datetime
    ) -> CacheEntry:
        return CacheEntry(value, stamp, key.currency)

    def _value_of(self, entry: CacheEntry) -> PriceQuote | None:
        return entry.quote

    def _is_fresh(self, entry: CacheEntry) -> bool:
        ttl = self._ttl() if entry.quote else max(self._ttl(), MISS_TTL)
        return self._clock() - entry.fetched_at < ttl
