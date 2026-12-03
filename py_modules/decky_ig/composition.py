from datetime import timedelta

import aiohttp

from decky_ig.application.caching_names import CachingNameResolver
from decky_ig.application.caching_provider import CachingProvider
from decky_ig.application.event_bus import EventBus
from decky_ig.application.facade import PluginFacade
from decky_ig.application.price_board import PriceBoard
from decky_ig.application.quote_service import QuoteService
from decky_ig.application.refresh_desk import RefreshDesk
from decky_ig.application.resilient import ResilientNames, ResilientProvider
from decky_ig.application.resolver import BatchResolver
from decky_ig.application.scanner import WishlistScanner
from decky_ig.application.settings_service import SettingsService
from decky_ig.application.subscribers import CacheInvalidator, EventLogger
from decky_ig.application.watcher import WishlistWatcher
from decky_ig.domain.circuit_breaker import CircuitBreaker
from decky_ig.domain.clock import utc_now
from decky_ig.domain.ports import EventPublisher, PriceProvider
from decky_ig.infrastructure.cef.client import CefClient
from decky_ig.infrastructure.cef.scripts import ScriptLibrary
from decky_ig.infrastructure.cef.wishlist_page import WishlistPage
from decky_ig.infrastructure.http_session import LazySession
from decky_ig.infrastructure.instant_gaming.catalog import SitemapCatalog
from decky_ig.infrastructure.instant_gaming.fetcher import HttpFetcher, user_agent
from decky_ig.infrastructure.instant_gaming.provider import (
    InstantGamingProvider,
)
from decky_ig.infrastructure.instant_gaming.rate_limiter import RateLimiter
from decky_ig.infrastructure.instant_gaming.robots import RobotsPolicy
from decky_ig.infrastructure.instant_gaming.sitemap import SitemapReader
from decky_ig.infrastructure.instant_gaming.slugs import CATALOG_FORMAT
from decky_ig.infrastructure.json_settings import JsonSettingsStore
from decky_ig.infrastructure.logo import load_logo_data_uri
from decky_ig.infrastructure.paths import AppPaths
from decky_ig.infrastructure.plugin_log import PluginLog
from decky_ig.infrastructure.sqlite.catalog_store import SqliteCatalogStore
from decky_ig.infrastructure.sqlite.database import Database
from decky_ig.infrastructure.sqlite.name_store import SqliteNameStore
from decky_ig.infrastructure.sqlite.quote_store import SqliteQuoteStore
from decky_ig.infrastructure.steam.app_names import SteamAppNames
from decky_ig.infrastructure.tls import build_context

CEF_URL = "http://127.0.0.1:8080"
REQUEST_INTERVAL = 1.0
STEAM_INTERVAL = 1.5
CEF_TIMEOUT = aiohttp.ClientTimeout(total=5)
HTTP_TIMEOUT = aiohttp.ClientTimeout(total=90)
CATALOG_MAX_AGE = timedelta(days=7)
QUOTE_FORMAT = 3
BREAKER_THRESHOLD = 5
BREAKER_COOLDOWN = timedelta(minutes=2)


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


class WorkerFactory:
    """Wires the use cases and the event subscribers around one provider."""

    def __init__(
        self,
        page: WishlistPage,
        settings: SettingsService,
        quotes: SqliteQuoteStore,
        bus: EventBus,
    ) -> None:
        self._page = page
        self._settings = settings
        self._quotes = quotes
        self._bus = bus

    def build(self, provider: PriceProvider) -> tuple[WishlistWatcher, WishlistScanner]:
        board = PriceBoard(utc_now, self._settings.ttl)
        CacheInvalidator(self._quotes, board).subscribe_to(self._bus)
        EventLogger().subscribe_to(self._bus)
        resolver = BatchResolver(QuoteService(provider, self._bus), board)
        desk = RefreshDesk(self._page, self._quotes, resolver)
        watcher = WishlistWatcher(self._page, resolver, self._settings, desk)
        scanner = WishlistScanner(self._page, resolver, self._settings, self._bus)
        return watcher, scanner


class FacadeBuilder:
    def __init__(self, paths: AppPaths, version: str = "dev") -> None:
        self._paths = paths
        self._version = version

    def build(self) -> PluginFacade:
        paths = self._paths
        database = Database(paths.database)
        store = JsonSettingsStore(paths.settings_file, paths.legacy_settings_file)
        settings = SettingsService(store)
        quotes = SqliteQuoteStore(database, QUOTE_FORMAT)
        quotes.prepare()
        bus = EventBus()
        factory = ProviderFactory(database, settings, quotes, bus, self._version)
        cef = CefClient(LazySession(self._cef_session), CEF_URL)
        page = self._page(cef)
        workers = WorkerFactory(page, settings, quotes, bus)
        watcher, scanner = workers.build(factory.build())
        return PluginFacade(
            settings=settings,
            watcher=watcher,
            scanner=scanner,
            events=bus,
            gateway=page,
            log=PluginLog(paths.log_file),
            closers=(factory.fetcher.close, cef.close),
        )

    @staticmethod
    def _cef_session() -> aiohttp.ClientSession:
        return aiohttp.ClientSession(timeout=CEF_TIMEOUT)

    def _page(self, cef: CefClient) -> WishlistPage:
        scripts = ScriptLibrary(self._paths.scripts_dir)
        return WishlistPage(cef, scripts, load_logo_data_uri(self._paths.logo_file))
