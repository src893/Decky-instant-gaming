from dataclasses import dataclass

from decky_ig.application.resolver import BatchResolver
from decky_ig.application.settings_service import SettingsService
from decky_ig.domain.models import GameRef
from decky_ig.domain.ports import WishlistGateway


@dataclass(frozen=True, slots=True)
class ScanReport:
    total: int
    matched: int


class WishlistScanner:
    def __init__(
        self,
        gateway: WishlistGateway,
        resolver: BatchResolver,
        settings: SettingsService,
    ) -> None:
        self._gateway = gateway
        self._resolver = resolver
        self._settings = settings

    async def scan(self) -> ScanReport:
        games = await self._read()
        while self._resolver.has_pending(games):
            if not await self._resolver.resolve(games):
                break
        quotes = self._resolver.visible(games)
        if games:
            await self._gateway.render(quotes)
        return ScanReport(len(games), len(quotes))

    async def _read(self) -> list[GameRef]:
        if not self._settings.current.enabled:
            return []
        return await self._gateway.read_all_games() or []
