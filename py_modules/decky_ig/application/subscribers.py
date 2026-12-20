import logging

from decky_ig.application.event_bus import EventBus
from decky_ig.application.price_board import PriceBoard
from decky_ig.domain.events import (
    CacheCleared,
    CatalogRefreshed,
    CurrencyChanged,
    QuotesResolved,
    ScanFinished,
)
from decky_ig.domain.ports import QuoteStore

LOG = logging.getLogger(__name__)


class CacheInvalidator:
    """Forgets every stored and displayed quote when prices can no longer be trusted."""

    def __init__(self, quotes: QuoteStore, board: PriceBoard) -> None:
        self._quotes = quotes
        self._board = board

    def subscribe_to(self, bus: EventBus) -> None:
        bus.subscribe(CatalogRefreshed, self._invalidate)
        bus.subscribe(CacheCleared, self._invalidate)

    def _invalidate(self, _event: object) -> None:
        self._quotes.clear()
        self._board.reset()


class BoardRefresher:
    """Drops the displayed quotes once the currency changes: wrong currency."""

    def __init__(self, board: PriceBoard) -> None:
        self._board = board

    def subscribe_to(self, bus: EventBus) -> None:
        bus.subscribe(CurrencyChanged, self._refresh)

    def _refresh(self, _event: CurrencyChanged) -> None:
        self._board.reset()


class EventLogger:
    """Writes the notable events to the plugin log."""

    def subscribe_to(self, bus: EventBus) -> None:
        bus.subscribe(QuotesResolved, self._quotes)
        bus.subscribe(ScanFinished, self._scan)
        bus.subscribe(CatalogRefreshed, self._catalog)

    @staticmethod
    def _quotes(event: QuotesResolved) -> None:
        if event.resolved < event.requested:
            LOG.warning(
                "%d of %d quote(s) unavailable",
                event.requested - event.resolved,
                event.requested,
            )

    @staticmethod
    def _scan(event: ScanFinished) -> None:
        LOG.info(
            "wishlist scan: %d game(s), %d with a badge", event.total, event.matched
        )

    @staticmethod
    def _catalog(event: CatalogRefreshed) -> None:
        LOG.info("catalog refreshed: %d product page(s)", event.entries)
