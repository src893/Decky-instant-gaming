import asyncio
from typing import cast

from decky_ig.application.facade import PluginFacade
from decky_ig.application.polling import PollingLoop
from decky_ig.application.scanner import ScanReport, WishlistScanner
from decky_ig.application.settings_service import SettingsService
from decky_ig.application.watcher import WishlistWatcher
from decky_ig.domain.ports import LayoutInspector, LogControl, QuoteStore
from decky_ig.domain.settings import Settings


class Journal:
    def __init__(self) -> None:
        self.events: list[str] = []

    def note(self, event: str) -> None:
        self.events.append(event)


class FakeWatcher:
    def __init__(self, journal: Journal) -> None:
        self.journal = journal

    async def stop(self) -> None:
        self.journal.note("stop")

    def reset(self) -> None:
        self.journal.note("reset")


class FakeScanner:
    async def scan(self) -> ScanReport:
        return ScanReport(3, 2)


class FakeQuotes:
    def __init__(self, journal: Journal) -> None:
        self.journal = journal

    def clear(self) -> None:
        self.journal.note("clear")


class FakeLayout:
    async def dump_price_block(self) -> str:
        return "<div>layout</div>"


class FakeLog:
    def reset(self) -> None:
        return None


class MemoryStore:
    def load(self) -> Settings:
        return Settings()

    def save(self, _settings: Settings) -> None:
        return None


def _facade(journal: Journal) -> PluginFacade:
    async def close() -> None:
        journal.note("close")

    return PluginFacade(
        SettingsService(MemoryStore()),
        cast(WishlistWatcher, FakeWatcher(journal)),
        cast(WishlistScanner, FakeScanner()),
        cast(QuoteStore, FakeQuotes(journal)),
        cast(LayoutInspector, FakeLayout()),
        cast(LogControl, FakeLog()),
        (close, close),
    )


def test_facade_updates_settings_and_returns_them() -> None:
    result = _facade(Journal()).update_settings({"enabled": False})
    assert result["enabled"] is False


def test_facade_clear_cache_empties_quotes_then_resets_the_watcher() -> None:
    journal = Journal()
    asyncio.run(_facade(journal).clear_cache())
    assert journal.events == ["clear", "reset"]


def test_facade_reports_scan_and_layout_dump() -> None:
    facade = _facade(Journal())
    assert asyncio.run(facade.scan_wishlist()) == {"total": 3, "matched": 2}
    assert asyncio.run(facade.dump_price_block()) == len("<div>layout</div>")


def test_facade_shutdown_stops_the_watcher_then_closes_resources() -> None:
    journal = Journal()
    asyncio.run(_facade(journal).shutdown())
    assert journal.events == ["stop", "close", "close"]


class FlakyAction:
    def __init__(self) -> None:
        self.calls = 0

    async def __call__(self) -> None:
        self.calls += 1
        if self.calls == 1:
            message = "boom"
            raise RuntimeError(message)


async def _run_for(action: FlakyAction, seconds: float) -> None:
    loop = PollingLoop(action, 0.001)
    loop.start()
    await asyncio.sleep(seconds)
    await loop.stop()


def test_polling_loop_repeats_survives_errors_and_stops() -> None:
    action = FlakyAction()
    asyncio.run(_run_for(action, 0.05))
    assert action.calls > 2


def test_stopping_a_loop_that_never_started_is_a_noop() -> None:
    asyncio.run(PollingLoop(lambda: asyncio.sleep(0), 1).stop())
