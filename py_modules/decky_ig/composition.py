from datetime import timedelta

import aiohttp

from decky_ig.application.caching_provider import CachingProvider
from decky_ig.application.facade import PluginFacade
from decky_ig.application.quote_service import QuoteService
from decky_ig.application.refresh_desk import RefreshDesk
from decky_ig.application.resolver import BatchResolver
from decky_ig.application.scanner import WishlistScanner
from decky_ig.application.settings_service import SettingsService
from decky_ig.application.watcher import WishlistWatcher
from decky_ig.domain.ports import PriceProvider
from decky_ig.infrastructure.cef.client import CefClient
from decky_ig.infrastructure.cef.scripts import ScriptLibrary
from decky_ig.infrastructure.cef.wishlist_page import WishlistPage
from decky_ig.infrastructure.http_session import LazySession
from decky_ig.infrastructure.instant_gaming.catalog import SitemapCatalog
from decky_ig.infrastructure.instant_gaming.fetcher import (
    USER_AGENT,
    HttpFetcher,
)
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
from decky_ig.infrastructure.sqlite.quote_store import SqliteQuoteStore
from decky_ig.infrastructure.tls import build_context

CEF_URL = "http://127.0.0.1:8080"
REQUEST_INTERVAL = 1.0
HTTP_TIMEOUT = aiohttp.ClientTimeout(total=90)
CATALOG_MAX_AGE = timedelta(days=7)
QUOTE_FORMAT = 3


class ProviderFactory:
    def __init__(
        self,
        database: Database,
        settings: SettingsService,
        quotes: SqliteQuoteStore,
    ) -> None:
        self._database = database
        self._settings = settings
        self._quotes = quotes
        limiter = RateLimiter(REQUEST_INTERVAL)
        policy = RobotsPolicy(USER_AGENT)
        self.fetcher = HttpFetcher(LazySession(self._session), limiter, policy)

    @staticmethod
    def _session() -> aiohttp.ClientSession:
        connector = aiohttp.TCPConnector(ssl=build_context())
        return aiohttp.ClientSession(
            connector=connector,
            headers={"User-Agent": USER_AGENT},
            timeout=HTTP_TIMEOUT,
        )

    def build(self) -> PriceProvider:
        store = SqliteCatalogStore(self._database, CATALOG_FORMAT)
        reader = SitemapReader(self.fetcher)
        catalog = SitemapCatalog(
            reader, store, CATALOG_MAX_AGE, on_refresh=self._quotes.clear
        )
        inner = InstantGamingProvider(catalog, self.fetcher)
        return CachingProvider(inner, self._quotes, self._settings.ttl)


class FacadeBuilder:
    def __init__(self, paths: AppPaths) -> None:
        self._paths = paths

    def build(self) -> PluginFacade:
        log = PluginLog(self._paths.log_file)
        database = Database(self._paths.database)
        settings = SettingsService(JsonSettingsStore(self._paths.settings_file))
        quotes = SqliteQuoteStore(database, QUOTE_FORMAT)
        factory = ProviderFactory(database, settings, quotes)
        cef = CefClient(LazySession(aiohttp.ClientSession), CEF_URL)
        page = self._page(cef)
        watcher, scanner = self._workers(page, factory.build(), settings, quotes)
        return PluginFacade(
            settings=settings,
            watcher=watcher,
            scanner=scanner,
            quotes=quotes,
            gateway=page,
            log=log,
            closers=(factory.fetcher.close, cef.close),
        )

    def _page(self, cef: CefClient) -> WishlistPage:
        scripts = ScriptLibrary(self._paths.scripts_dir)
        return WishlistPage(cef, scripts, load_logo_data_uri(self._paths.logo_file))

    @staticmethod
    def _workers(
        page: WishlistPage,
        provider: PriceProvider,
        settings: SettingsService,
        quotes: SqliteQuoteStore,
    ) -> tuple[WishlistWatcher, WishlistScanner]:
        resolver = BatchResolver(QuoteService(provider))
        desk = RefreshDesk(page, quotes, resolver)
        watcher = WishlistWatcher(page, resolver, settings, desk)
        return watcher, WishlistScanner(page, resolver, settings)
