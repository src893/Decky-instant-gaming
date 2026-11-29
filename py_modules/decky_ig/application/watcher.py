from datetime import timedelta

from decky_ig.application.polling import PollingLoop
from decky_ig.application.refresh_desk import RefreshDesk
from decky_ig.application.resolver import BATCH_SIZE, BatchResolver
from decky_ig.application.settings_service import SettingsService
from decky_ig.domain.clock import utc_now
from decky_ig.domain.cooldown import Cooldown
from decky_ig.domain.models import GameRef
from decky_ig.domain.ports import WishlistGateway

POLL_SECONDS = 1.5
RETRY_DELAY = timedelta(seconds=30)
__all__ = ["BATCH_SIZE", "WishlistWatcher"]


class WishlistWatcher:
    def __init__(
        self,
        gateway: WishlistGateway,
        resolver: BatchResolver,
        settings: SettingsService,
        desk: RefreshDesk,
    ) -> None:
        self._gateway = gateway
        self._desk = desk
        self._resolver = resolver
        self._settings = settings
        self._retry = Cooldown(utc_now, RETRY_DELAY)
        self._loop = PollingLoop(self._tick, POLL_SECONDS)

    def start(self) -> None:
        self._loop.start()

    async def stop(self) -> None:
        await self._loop.stop()

    def reset(self) -> None:
        self._resolver.reset()

    async def _tick(self) -> None:
        await self._desk.apply()
        games = await self._read_games()
        if not games:
            return
        await self._resolve_new(games)
        await self._gateway.render(self._resolver.visible(games))

    async def _read_games(self) -> list[GameRef] | None:
        if not self._settings.current.enabled:
            return None
        return await self._gateway.read_games()

    async def _resolve_new(self, games: list[GameRef]) -> None:
        if self._retry.active:
            return
        if not await self._resolver.resolve(games, BATCH_SIZE):
            self._retry.start()
