from datetime import timedelta

from tests.fakes import FakeClock

from decky_ig.application.event_bus import EventBus
from decky_ig.application.price_board import PriceBoard
from decky_ig.application.subscribers import BoardRefresher
from decky_ig.domain.events import CurrencyChanged
from decky_ig.domain.market import Currency
from decky_ig.domain.models import GameRef, PriceQuote
from decky_ig.domain.money import Money


def test_a_currency_change_empties_the_board() -> None:
    board = PriceBoard(FakeClock(), lambda: timedelta(hours=6))
    bus = EventBus()
    BoardRefresher(board).subscribe_to(bus)
    game = GameRef(1, "A")
    board.record({1: PriceQuote("u", Money(100, "EUR"))})
    assert board.visible([game])
    bus.publish(CurrencyChanged(Currency.GBP))
    assert board.visible([game]) == {}
    assert board.pending([game]) == [game]
