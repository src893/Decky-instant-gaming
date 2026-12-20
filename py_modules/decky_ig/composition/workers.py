from decky_ig.application.event_bus import EventBus
from decky_ig.application.price_board import PriceBoard
from decky_ig.application.quote_service import QuoteService
from decky_ig.application.refresh_desk import RefreshDesk
from decky_ig.application.resolver import BatchResolver
from decky_ig.application.scanner import WishlistScanner
from decky_ig.application.settings_service import SettingsService
from decky_ig.application.subscribers import (
    BoardRefresher,
    CacheInvalidator,
    EventLogger,
)
from decky_ig.application.watcher import WishlistWatcher
from decky_ig.domain.clock import utc_now
from decky_ig.domain.ports import NameWarmer, PriceProvider
from decky_ig.infrastructure.cef.wishlist_page import WishlistPage
from decky_ig.infrastructure.sqlite.quote_store import SqliteQuoteStore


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

    def build(
        self, provider: PriceProvider, warmer: NameWarmer
    ) -> tuple[WishlistWatcher, WishlistScanner]:
        board = PriceBoard(utc_now, self._settings.ttl)
        CacheInvalidator(self._quotes, board).subscribe_to(self._bus)
        BoardRefresher(board).subscribe_to(self._bus)
        EventLogger().subscribe_to(self._bus)
        resolver = BatchResolver(QuoteService(provider, self._bus), board, warmer)
        desk = RefreshDesk(self._page, self._quotes, resolver)
        watcher = WishlistWatcher(self._page, resolver, self._settings, desk)
        scanner = WishlistScanner(self._page, resolver, self._settings, self._bus)
        return watcher, scanner
