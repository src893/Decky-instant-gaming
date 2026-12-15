from decky_ig.application.market_resolver import (
    CurrencyChain,
    MarketResolver,
    StaticCurrencies,
)
from decky_ig.composition.config import STEAM_INTERVAL
from decky_ig.infrastructure.cef.contracts import CefPort, ScriptSource
from decky_ig.infrastructure.cef.market_source import CefMarketSource
from decky_ig.infrastructure.http_session import LazySession
from decky_ig.infrastructure.instant_gaming.rate_limiter import RateLimiter
from decky_ig.infrastructure.steam.country_currency import SteamCountryCurrency


def build_market_resolver(
    cef: CefPort, scripts: ScriptSource, http: LazySession
) -> MarketResolver:
    probe = SteamCountryCurrency(http, RateLimiter(STEAM_INTERVAL))
    currencies = CurrencyChain(StaticCurrencies(), probe)
    return MarketResolver(CefMarketSource(cef, scripts), currencies)
