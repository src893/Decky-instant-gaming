import logging
from dataclasses import replace
from datetime import UTC, datetime, timedelta

from decky_ig.domain.clock import Clock, utc_now
from decky_ig.domain.events import CurrencyChanged, NoEvents
from decky_ig.domain.market import Currency, Market, supported_currency
from decky_ig.domain.ports import AccountCurrencySource, EventPublisher, MarketReader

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
        events: EventPublisher | None = None,
        clock: Clock = utc_now,
    ) -> None:
        self._inner = inner
        self._source = source
        self._clock = clock
        self._events = events or NoEvents()
        self._announced: Currency | None = None
        self._code: Currency | None = None
        self._expires = NEVER

    async def current(self) -> Market:
        market = await self._inner.current()
        code = await self.code()
        market = replace(market, currency=code) if code else market
        self._announce(market.currency)
        return market

    def _announce(self, currency: Currency) -> None:
        if currency != self._announced:
            self._announced = currency
            self._events.publish(CurrencyChanged(currency))

    async def code(self) -> Currency | None:
        if self._clock() >= self._expires:
            await self.refresh()
        return self._code

    async def refresh(self) -> Currency | None:
        found = await self._source.read()
        valid = supported_currency(found)
        self._expires = self._clock() + (ACCOUNT_TTL if valid else RETRY_DELAY)
        if valid and valid != self._code:
            LOG.info("market: account currency %s", valid)
            self._code = valid
        return self._code

    async def is_open(self) -> bool:
        return await self._source.is_open()
