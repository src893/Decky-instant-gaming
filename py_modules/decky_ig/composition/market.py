from decky_ig.application.account_market import AccountMarket
from decky_ig.application.market_resolver import (
    CurrencyChain,
    MarketResolver,
    StaticCurrencies,
)
from decky_ig.composition.config import STEAM_INTERVAL
from decky_ig.domain.ports import EventPublisher
from decky_ig.infrastructure.cef.account_source import CefAccountCurrency
from decky_ig.infrastructure.cef.contracts import CefPort, ScriptSource
from decky_ig.infrastructure.cef.market_source import CefMarketSource
from decky_ig.infrastructure.http_session import LazySession
from decky_ig.infrastructure.instant_gaming.rate_limiter import RateLimiter
from decky_ig.infrastructure.steam.country_currency import SteamCountryCurrency


def build_market(
    cef: CefPort, scripts: ScriptSource, http: LazySession, events: EventPublisher
) -> AccountMarket:
    probe = SteamCountryCurrency(http, RateLimiter(STEAM_INTERVAL))
    currencies = CurrencyChain(StaticCurrencies(), probe)
    steam = MarketResolver(CefMarketSource(cef, scripts), currencies)
    return AccountMarket(steam, CefAccountCurrency(cef, scripts), events)
