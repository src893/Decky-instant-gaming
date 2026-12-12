import asyncio

from decky_ig.application.price_board import PriceBoard
from decky_ig.application.quote_service import QuoteService
from decky_ig.domain.models import GameRef, PriceQuote
from decky_ig.domain.ports import NameWarmer

BATCH_SIZE = 8


class BatchResolver:
    def __init__(
        self,
        service: QuoteService,
        board: PriceBoard,
        warmer: NameWarmer | None = None,
    ) -> None:
        self._service = service
        self._board = board
        self._warmer = warmer
        self._lock = asyncio.Lock()

    def has_pending(self, games: list[GameRef]) -> bool:
        return bool(self._board.pending(games))

    def visible(self, games: list[GameRef]) -> dict[int, PriceQuote]:
        return self._board.visible(games)

    def forget(self, app_ids: list[int]) -> None:
        self._board.forget(app_ids)

    async def resolve(self, games: list[GameRef], limit: int = BATCH_SIZE) -> bool:
        async with self._lock:
            pending = self._board.pending(games)
            if pending and self._warmer is not None:
                await self._warmer.prefetch([game.app_id for game in pending])
            batch = pending[:limit]
            outcomes = await self._service.resolve(batch) if batch else {}
            self._board.record(outcomes)
            return len(outcomes) == len(batch)
