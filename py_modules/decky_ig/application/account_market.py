import logging
from dataclasses import replace
from datetime import UTC, datetime, timedelta

from decky_ig.domain.clock import Clock, utc_now
from decky_ig.domain.market import SUPPORTED_CURRENCIES, Market
from decky_ig.domain.ports import AccountCurrencySource, MarketReader

LOG = logging.getLogger(__name__)
ACCOUNT_TTL = timedelta(minutes=10)
RETRY_DELAY = timedelta(seconds=30)
NEVER = datetime.min.replace(tzinfo=UTC)


class AccountMarket:
    """Decorator: the currency of the player's Instant Gaming account wins.

    Without a connected account the wrapped market is returned unchanged.
    The last known account currency is kept until another one is read.
    """

    def __init__(
        self,
        inner: MarketReader,
        source: AccountCurrencySource,
        clock: Clock = utc_now,
    ) -> None:
        self._inner = inner
        self._source = source
        self._clock = clock
        self._code: str | None = None
        self._expires = NEVER

    async def current(self) -> Market:
        market = await self._inner.current()
        code = await self.code()
        return replace(market, currency=code) if code else market

    async def code(self) -> str | None:
        if self._clock() >= self._expires:
            await self.refresh()
        return self._code

    async def refresh(self) -> str | None:
        found = await self._source.read()
        valid = found if found in SUPPORTED_CURRENCIES else None
        self._expires = self._clock() + (ACCOUNT_TTL if valid else RETRY_DELAY)
        if valid and valid != self._code:
            LOG.info("market: account currency %s", valid)
            self._code = valid
        return self._code

    async def close(self) -> None:
        await self._source.close()
