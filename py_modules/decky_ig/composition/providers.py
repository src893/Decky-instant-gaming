import aiohttp

from decky_ig.application.caching_names import CachingNameResolver
from decky_ig.application.caching_provider import CachingProvider
from decky_ig.application.resilient import ResilientNames, ResilientProvider
from decky_ig.application.settings_service import SettingsService
from decky_ig.composition.config import (
    BREAKER_COOLDOWN,
    BREAKER_THRESHOLD,
    CATALOG_MAX_AGE,
    HTTP_TIMEOUT,
    REQUEST_INTERVAL,
    STEAM_INTERVAL,
)
from decky_ig.domain.circuit_breaker import CircuitBreaker
from decky_ig.domain.clock import utc_now
from decky_ig.domain.ports import EventPublisher, PriceProvider
from decky_ig.infrastructure.http_session import LazySession
from decky_ig.infrastructure.instant_gaming.catalog import SitemapCatalog
from decky_ig.infrastructure.instant_gaming.fetcher import HttpFetcher, user_agent
from decky_ig.infrastructure.instant_gaming.provider import InstantGamingProvider
from decky_ig.infrastructure.instant_gaming.rate_limiter import RateLimiter
from decky_ig.infrastructure.instant_gaming.robots import RobotsPolicy
from decky_ig.infrastructure.instant_gaming.sitemap import SitemapReader
from decky_ig.infrastructure.instant_gaming.slugs import CATALOG_FORMAT
from decky_ig.infrastructure.sqlite.catalog_store import SqliteCatalogStore
from decky_ig.infrastructure.sqlite.database import Database
from decky_ig.infrastructure.sqlite.name_store import SqliteNameStore
from decky_ig.infrastructure.sqlite.quote_store import SqliteQuoteStore
from decky_ig.infrastructure.steam.app_names import SteamAppNames
from decky_ig.infrastructure.tls import build_context


def _breaker() -> CircuitBreaker:
    return CircuitBreaker(utc_now, BREAKER_THRESHOLD, BREAKER_COOLDOWN)


class ProviderFactory:
    def __init__(
        self,
        database: Database,
        settings: SettingsService,
        quotes: SqliteQuoteStore,
        events: EventPublisher,
        version: str,
    ) -> None:
        self._database = database
        self._settings = settings
        self._quotes = quotes
        self._events = events
        self._agent = user_agent(version)
        self._http = LazySession(self._session)
        limiter = RateLimiter(REQUEST_INTERVAL)
        self.fetcher = HttpFetcher(self._http, limiter, RobotsPolicy(self._agent))

    def _session(self) -> aiohttp.ClientSession:
        connector = aiohttp.TCPConnector(ssl=build_context())
        return aiohttp.ClientSession(
            connector=connector,
            headers={"User-Agent": self._agent},
            timeout=HTTP_TIMEOUT,
        )

    def build(self) -> PriceProvider:
        store = SqliteCatalogStore(self._database, CATALOG_FORMAT)
        reader = SitemapReader(self.fetcher)
        catalog = SitemapCatalog(reader, store, CATALOG_MAX_AGE, events=self._events)
        site = InstantGamingProvider(catalog, self.fetcher, names=self._names())
        inner = ResilientProvider(site, _breaker())
        return CachingProvider(inner, self._quotes, self._settings.ttl)

    def _names(self) -> CachingNameResolver:
        steam = SteamAppNames(self._http, RateLimiter(STEAM_INTERVAL))
        return CachingNameResolver(
            ResilientNames(steam, _breaker()), SqliteNameStore(self._database)
        )
