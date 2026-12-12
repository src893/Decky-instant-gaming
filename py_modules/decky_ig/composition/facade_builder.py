import aiohttp

from decky_ig.application.event_bus import EventBus
from decky_ig.application.facade import PluginFacade
from decky_ig.application.settings_service import SettingsService
from decky_ig.composition.config import CEF_TIMEOUT, CEF_URL, QUOTE_FORMAT
from decky_ig.composition.providers import ProviderFactory
from decky_ig.composition.workers import WorkerFactory
from decky_ig.infrastructure.cef.client import CefClient
from decky_ig.infrastructure.cef.scripts import ScriptLibrary
from decky_ig.infrastructure.cef.wishlist_page import WishlistPage
from decky_ig.infrastructure.http_session import LazySession
from decky_ig.infrastructure.json_settings import JsonSettingsStore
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
        quotes = SqliteQuoteStore(database, QUOTE_FORMAT)
        quotes.prepare()
        bus = EventBus()
        factory = ProviderFactory(database, settings, quotes, bus, self._version)
        cef = CefClient(LazySession(self._cef_session), CEF_URL)
        page = self._page(cef)
        workers = WorkerFactory(page, settings, quotes, bus)
        watcher, scanner = workers.build(factory.build(), factory.warmer)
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
