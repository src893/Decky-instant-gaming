from decky_ig.application.polling import PollingLoop
from decky_ig.application.refresh_desk import RefreshDesk
from decky_ig.application.resolver import BATCH_SIZE, BatchResolver
from decky_ig.application.settings_service import SettingsService
from decky_ig.application.watcher_phases import Dormant, Phase, Resolving, Showing
from decky_ig.domain.models import GameRef
from decky_ig.domain.ports import WishlistGateway

POLL_SECONDS = 1.5
__all__ = ["BATCH_SIZE", "WishlistWatcher"]


class WishlistWatcher:
    """Polls the wishlist page and delegates each tick to the matching phase."""

    def __init__(
        self,
        gateway: WishlistGateway,
        resolver: BatchResolver,
        settings: SettingsService,
        desk: RefreshDesk,
    ) -> None:
        self._gateway = gateway
        self._desk = desk
        self._settings = settings
        self._dormant = Dormant()
        self._showing = Showing(resolver, gateway)
        self._resolving = Resolving(resolver, gateway)
        self._loop = PollingLoop(self._tick, POLL_SECONDS)

    def start(self) -> None:
        self._loop.start()

    async def stop(self) -> None:
        await self._loop.stop()

    async def _tick(self) -> None:
        await self._desk.apply()
        phase, games = await self._observe()
        await phase.run(games)

    async def _observe(self) -> tuple[Phase, list[GameRef]]:
        games = await self._games()
        if not games:
            return self._dormant, []
        cooling = self._resolving.retry.active
        return (self._showing if cooling else self._resolving), games

    async def _games(self) -> list[GameRef]:
        if not self._settings.current.enabled:
            return []
        return await self._gateway.read_games() or []
