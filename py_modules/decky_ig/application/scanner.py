from dataclasses import dataclass
from typing import TypedDict

from decky_ig.application.resolver import BatchResolver
from decky_ig.application.settings_service import SettingsService
from decky_ig.domain.events import NoEvents, ScanFinished
from decky_ig.domain.models import GameRef
from decky_ig.domain.ports import EventPublisher, WishlistGateway


class ScanPayload(TypedDict):
    total: int
    matched: int


@dataclass(frozen=True, slots=True)
class ScanReport:
    total: int
    matched: int

    def as_payload(self) -> ScanPayload:
        return {"total": self.total, "matched": self.matched}


class WishlistScanner:
    def __init__(
        self,
        gateway: WishlistGateway,
        resolver: BatchResolver,
        settings: SettingsService,
        events: EventPublisher | None = None,
    ) -> None:
        self._gateway = gateway
        self._resolver = resolver
        self._settings = settings
        self._events = events or NoEvents()

    async def scan(self) -> ScanReport:
        games = await self._read()
        while self._resolver.has_pending(games):
            if not await self._resolver.resolve(games):
                break
        quotes = self._resolver.visible(games)
        if games:
            await self._gateway.render(quotes)
        matched = sum(quote is not None for quote in quotes.values())
        report = ScanReport(len(games), matched)
        self._events.publish(ScanFinished(report.total, report.matched))
        return report

    async def _read(self) -> list[GameRef]:
        if not self._settings.current.enabled:
            return []
        return await self._gateway.read_all_games() or []
