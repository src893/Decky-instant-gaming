import asyncio
import logging

from decky_ig.domain.errors import ProviderUnavailableError
from decky_ig.domain.models import GameRef, Outcome, PriceQuote
from decky_ig.domain.ports import PriceProvider

LOG = logging.getLogger(__name__)
DEFAULT_CONCURRENCY = 3


class QuoteService:
    def __init__(
        self, provider: PriceProvider, concurrency: int = DEFAULT_CONCURRENCY
    ) -> None:
        self._provider = provider
        self._gate = asyncio.Semaphore(concurrency)

    async def resolve(self, games: list[GameRef]) -> dict[int, PriceQuote | None]:
        outcomes = await asyncio.gather(*(self._lookup(g) for g in games))
        self._report_failures(outcomes)
        return {o.app_id: o.quote for o in outcomes if o is not None}

    async def _lookup(self, game: GameRef) -> Outcome | None:
        async with self._gate:
            try:
                quote = await self._provider.find(game)
            except ProviderUnavailableError:
                return None
        return Outcome(game.app_id, quote)

    @staticmethod
    def _report_failures(outcomes: list[Outcome | None]) -> None:
        failed = outcomes.count(None)
        if failed:
            LOG.warning("provider unavailable for %d game(s)", failed)
