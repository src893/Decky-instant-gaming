import logging
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

from decky_ig.application.account_service import AccountService
from decky_ig.application.locale_service import LocaleService
from decky_ig.application.scanner import ScanPayload, WishlistScanner
from decky_ig.application.settings_service import SettingsPayload, SettingsService
from decky_ig.application.watcher import WishlistWatcher
from decky_ig.domain.events import CacheCleared
from decky_ig.domain.locale import Texts
from decky_ig.domain.ports import (
    EventPublisher,
    LayoutInspector,
    LogControl,
    MarketReader,
)

LOG = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class PluginFacade:
    """Single entry point of the use cases; callers never reach its parts."""

    settings: SettingsService
    watcher: WishlistWatcher
    scanner: WishlistScanner
    events: EventPublisher
    gateway: LayoutInspector
    log: LogControl
    market: MarketReader
    account: AccountService
    locale: LocaleService
    closers: tuple[Callable[[], Awaitable[None]], ...]

    def start(self) -> None:
        self.watcher.start()

    def get_settings(self) -> SettingsPayload:
        return self.settings.as_payload()

    def update_settings(self, changes: dict[str, Any]) -> SettingsPayload:
        self.settings.update(changes)
        return self.settings.as_payload()

    def get_messages(self, language: str | None) -> Texts:
        return self.locale.messages(language)

    def reset_logs(self) -> None:
        self.log.reset()

    async def clear_cache(self) -> None:
        self.events.publish(CacheCleared())

    async def scan_wishlist(self) -> ScanPayload:
        await self.market.current()
        return (await self.scanner.scan()).as_payload()

    async def dump_price_block(self) -> int:
        html = await self.gateway.dump_price_block()
        LOG.info("wishlist layout dump: %s", html)
        return len(html)

    async def shutdown(self) -> None:
        await self.watcher.stop()
        for close in self.closers:
            await close()
