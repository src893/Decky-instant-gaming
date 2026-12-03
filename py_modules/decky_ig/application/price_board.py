from collections.abc import Callable
from datetime import datetime, timedelta

from decky_ig.domain.models import GameRef, PriceQuote


class PriceBoard:
    """In-memory view of the quotes, refreshed once their TTL has elapsed."""

    def __init__(
        self, clock: Callable[[], datetime], ttl: Callable[[], timedelta]
    ) -> None:
        self._clock = clock
        self._ttl = ttl
        self._quotes: dict[int, PriceQuote] = {}
        self._attempted: dict[int, datetime] = {}

    def pending(self, games: list[GameRef]) -> list[GameRef]:
        return [g for g in games if self._is_due(g.app_id)]

    def record(self, outcomes: dict[int, PriceQuote | None]) -> None:
        now = self._clock()
        self._attempted.update(dict.fromkeys(outcomes, now))
        self._quotes.update({k: q for k, q in outcomes.items() if q})
        for app_id in [k for k, q in outcomes.items() if q is None]:
            self._quotes.pop(app_id, None)

    def visible(self, games: list[GameRef]) -> dict[int, PriceQuote]:
        return {
            g.app_id: self._quotes[g.app_id] for g in games if g.app_id in self._quotes
        }

    def forget(self, app_ids: list[int]) -> None:
        for app_id in app_ids:
            self._attempted.pop(app_id, None)
            self._quotes.pop(app_id, None)

    def reset(self) -> None:
        self._quotes.clear()
        self._attempted.clear()

    def _is_due(self, app_id: int) -> bool:
        stamp = self._attempted.get(app_id)
        return stamp is None or self._clock() - stamp >= self._ttl()
