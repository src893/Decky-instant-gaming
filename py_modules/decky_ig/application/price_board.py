from decky_ig.domain.models import GameRef, PriceQuote


class PriceBoard:
    def __init__(self) -> None:
        self._quotes: dict[int, PriceQuote] = {}
        self._attempted: set[int] = set()

    def pending(self, games: list[GameRef]) -> list[GameRef]:
        return [g for g in games if g.app_id not in self._attempted]

    def record(self, outcomes: dict[int, PriceQuote | None]) -> None:
        self._attempted.update(outcomes)
        self._quotes.update({k: q for k, q in outcomes.items() if q})

    def visible(self, games: list[GameRef]) -> dict[int, PriceQuote]:
        return {
            g.app_id: self._quotes[g.app_id] for g in games if g.app_id in self._quotes
        }

    def forget(self, app_ids: list[int]) -> None:
        self._attempted.difference_update(app_ids)
        for app_id in app_ids:
            self._quotes.pop(app_id, None)

    def reset(self) -> None:
        self._quotes.clear()
        self._attempted.clear()
