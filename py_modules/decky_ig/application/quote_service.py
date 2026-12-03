import asyncio

from decky_ig.domain.errors import ProviderUnavailableError
from decky_ig.domain.events import NoEvents, QuotesResolved
from decky_ig.domain.models import GameRef, Outcome, PriceQuote
from decky_ig.domain.ports import EventPublisher, PriceProvider


class QuoteService:
    """Resolves a batch of games; the provider's rate limiter paces the traffic."""

    def __init__(
        self, provider: PriceProvider, events: EventPublisher | None = None
    ) -> None:
        self._provider = provider
        self._events = events or NoEvents()

    async def resolve(self, games: list[GameRef]) -> dict[int, PriceQuote | None]:
        outcomes = await asyncio.gather(*(self._lookup(g) for g in games))
        found = {o.app_id: o.quote for o in outcomes if o is not None}
        self._events.publish(QuotesResolved(len(games), len(found)))
        return found

    async def _lookup(self, game: GameRef) -> Outcome | None:
        try:
            quote = await self._provider.find(game)
        except ProviderUnavailableError:
            return None
        return Outcome(game.app_id, quote)
