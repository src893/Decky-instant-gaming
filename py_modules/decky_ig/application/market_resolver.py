import logging
from datetime import UTC, datetime, timedelta

from decky_ig.domain.clock import Clock, utc_now
from decky_ig.domain.errors import ProviderUnavailableError
from decky_ig.domain.market import (
    COUNTRY_CURRENCIES,
    DEFAULT_MARKET,
    Market,
    effective_currency,
    known_country,
    site_language,
)
from decky_ig.domain.ports import CountryCurrencies, MarketSource

LOG = logging.getLogger(__name__)
MARKET_TTL = timedelta(minutes=10)
RETRY_DELAY = timedelta(seconds=30)
NEVER = datetime.min.replace(tzinfo=UTC)


class StaticCurrencies:
    """Countries whose Steam currency is already known."""

    async def currency_of(self, country: str) -> str | None:
        known = known_country(country)
        return COUNTRY_CURRENCIES.get(known) if known else None


class CurrencyChain:
    """Chain of responsibility: the first link that knows the country answers."""

    def __init__(self, *links: CountryCurrencies) -> None:
        self._links = links

    async def currency_of(self, country: str) -> str | None:
        for link in self._links:
            code = await link.currency_of(country)
            if code:
                return code
        return None


class MarketResolver:
    """The player's market, re-read now and then, never worse than the last one."""

    def __init__(
        self,
        source: MarketSource,
        currencies: CountryCurrencies,
        clock: Clock = utc_now,
    ) -> None:
        self._source = source
        self._currencies = currencies
        self._clock = clock
        self._market = DEFAULT_MARKET
        self._read = False
        self._expires = NEVER

    async def current(self) -> Market:
        now = self._clock()
        if now < self._expires:
            return self._market
        found = await self._discover()
        self._expires = now + (MARKET_TTL if found else RETRY_DELAY)
        if found is None:
            LOG.info("market: not readable, keeping %s", self._market)
        elif not self._read or found != self._market:
            LOG.info("market: %s", found)
            self._market, self._read = found, True
        return self._market

    async def _discover(self) -> Market | None:
        try:
            locale = await self._source.read()
            if locale is None:
                return None
            code = await self._currencies.currency_of(locale.country)
        except ProviderUnavailableError:
            return None
        return Market(
            site_language(locale.steam_language),
            known_country(locale.country),
            effective_currency(code),
        )
