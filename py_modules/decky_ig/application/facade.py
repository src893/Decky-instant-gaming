import asyncio
import logging
from collections.abc import Awaitable, Callable
from dataclasses import asdict, astuple, dataclass

from decky_ig.application.scanner import WishlistScanner
from decky_ig.application.settings_service import SettingsService
from decky_ig.application.watcher import WishlistWatcher
from decky_ig.domain.ports import LayoutInspector, LogControl, QuoteStore

LOG = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class PluginFacade:
    settings: SettingsService
    watcher: WishlistWatcher
    scanner: WishlistScanner
    quotes: QuoteStore
    gateway: LayoutInspector
    log: LogControl
    closers: tuple[Callable[[], Awaitable[None]], ...]

    def update_settings(self, changes: dict[str, object]) -> dict[str, object]:
        self.settings.update(changes)
        return self.settings.as_dict()

    async def clear_cache(self) -> None:
        await asyncio.to_thread(self.quotes.clear)
        self.watcher.reset()

    async def scan_wishlist(self) -> dict[str, int]:
        report = await self.scanner.scan()
        LOG.info("wishlist scan: %d game(s), %d with a badge", *astuple(report))
        return asdict(report)

    async def dump_price_block(self) -> int:
        html = await self.gateway.dump_price_block()
        LOG.info("wishlist layout dump: %s", html)
        return len(html)

    async def shutdown(self) -> None:
        await self.watcher.stop()
        for close in self.closers:
            await close()
