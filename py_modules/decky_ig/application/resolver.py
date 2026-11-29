import asyncio

from decky_ig.application.price_board import PriceBoard
from decky_ig.application.quote_service import QuoteService
from decky_ig.domain.models import GameRef, PriceQuote

BATCH_SIZE = 8


class BatchResolver:
    def __init__(self, service: QuoteService) -> None:
        self._service = service
        self._board = PriceBoard()
        self._lock = asyncio.Lock()

    def has_pending(self, games: list[GameRef]) -> bool:
        return bool(self._board.pending(games))

    def visible(self, games: list[GameRef]) -> dict[int, PriceQuote]:
        return self._board.visible(games)

    def forget(self, app_ids: list[int]) -> None:
        self._board.forget(app_ids)

    def reset(self) -> None:
        self._board.reset()

    async def resolve(self, games: list[GameRef], limit: int = BATCH_SIZE) -> bool:
        async with self._lock:
            batch = self._board.pending(games)[:limit]
            outcomes = await self._service.resolve(batch) if batch else {}
            self._board.record(outcomes)
            return len(outcomes) == len(batch)
