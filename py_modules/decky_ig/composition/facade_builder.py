import aiohttp

from decky_ig.application.account_service import AccountService
from decky_ig.application.event_bus import EventBus
from decky_ig.application.facade import PluginFacade
from decky_ig.application.locale_service import LocaleService
from decky_ig.application.settings_service import SettingsService
from decky_ig.composition.config import CEF_TIMEOUT, CEF_URL, QUOTE_FORMAT
from decky_ig.composition.market import build_market
from decky_ig.composition.providers import ProviderFactory
from decky_ig.composition.workers import WorkerFactory
from decky_ig.infrastructure.cef.client import CefClient
from decky_ig.infrastructure.cef.scripts import ScriptLibrary
from decky_ig.infrastructure.cef.wishlist_page import WishlistPage
from decky_ig.infrastructure.http_session import LazySession
from decky_ig.infrastructure.json_settings import JsonSettingsStore
from decky_ig.infrastructure.locales import JsonMessageCatalog
from decky_ig.infrastructure.logo import load_logo_data_uri
from decky_ig.infrastructure.paths import AppPaths
from decky_ig.infrastructure.plugin_log import PluginLog
from decky_ig.infrastructure.sqlite.database import Database
from decky_ig.infrastructure.sqlite.quote_store import SqliteQuoteStore


class FacadeBuilder:
    def __init__(self, paths: AppPaths, version: str = "dev") -> None:
        self._paths = paths
        self._version = version

    def build(self) -> PluginFacade:
        paths = self._paths
        database = Database(paths.database)
        store = JsonSettingsStore(paths.settings_file, paths.legacy_settings_file)
        settings = SettingsService(store)
        quotes = self._quotes(database, self._version)
        bus = EventBus()
        factory = ProviderFactory(database, settings, quotes, bus, self._version)
        return self._wire(settings, quotes, bus, factory)

    def _wire(
        self,
        settings: SettingsService,
        quotes: SqliteQuoteStore,
        bus: EventBus,
        factory: ProviderFactory,
    ) -> PluginFacade:
        paths = self._paths
        cef = CefClient(LazySession(self._cef_session), CEF_URL)
        locale = LocaleService(JsonMessageCatalog(paths.locales_dir))
        scripts = ScriptLibrary(paths.scripts_dir, locale.page_texts())
        market = build_market(cef, scripts, factory.http, bus)
        page = WishlistPage(cef, scripts, load_logo_data_uri(paths.logo_file))
        workers = WorkerFactory(page, settings, quotes, bus)
        watcher, scanner = workers.build(factory.build(market), factory.warmer)
        closers = (factory.fetcher.close, cef.close)
        log = PluginLog(paths.log_file)
        account = AccountService(market, settings, self._version)
        return PluginFacade(
            settings, watcher, scanner, bus, page, log, market, account, locale, closers
        )

    @staticmethod
    def _quotes(database: Database, release: str) -> SqliteQuoteStore:
        quotes = SqliteQuoteStore(database, QUOTE_FORMAT)
        quotes.prepare()
        quotes.forget_misses(release)
        return quotes

    @staticmethod
    def _cef_session() -> aiohttp.ClientSession:
        return aiohttp.ClientSession(timeout=CEF_TIMEOUT)
