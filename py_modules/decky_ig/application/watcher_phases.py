from datetime import timedelta
from typing import Protocol

from decky_ig.application.resolver import BATCH_SIZE, BatchResolver
from decky_ig.domain.clock import utc_now
from decky_ig.domain.cooldown import Cooldown
from decky_ig.domain.models import GameRef
from decky_ig.domain.ports import BadgeRenderer

RETRY_DELAY = timedelta(seconds=30)


class Phase(Protocol):
    """State pattern: what one polling tick does, given what the page shows."""

    async def run(self, games: list[GameRef]) -> None: ...


class Dormant:
    """Disabled, or no wishlist on screen: nothing to do."""

    async def run(self, games: list[GameRef]) -> None:
        """Do nothing."""


class Showing:
    """Draws what is already known, without asking the network (cooling down)."""

    def __init__(self, resolver: BatchResolver, renderer: BadgeRenderer) -> None:
        self._resolver = resolver
        self._renderer = renderer

    async def run(self, games: list[GameRef]) -> None:
        await self._renderer.render(self._resolver.visible(games))


class Resolving(Showing):
    """Resolves the next batch, then draws; a partial failure starts a cooldown."""

    def __init__(
        self,
        resolver: BatchResolver,
        renderer: BadgeRenderer,
        retry: Cooldown | None = None,
    ) -> None:
        super().__init__(resolver, renderer)
        self.retry = retry or Cooldown(utc_now, RETRY_DELAY)

    async def run(self, games: list[GameRef]) -> None:
        if not await self._resolver.resolve(games, BATCH_SIZE):
            self.retry.start()
        await super().run(games)
