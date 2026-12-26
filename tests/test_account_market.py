from datetime import timedelta

import aiohttp
import pytest
from tests.fakes import FakeClock, FixedMarket
from tests.test_market import Client, Scripts, _run

from decky_ig.application.account_market import (
    AccountMarket,
)
from decky_ig.application.policies import MARKET_TTL, RETRY_DELAY
from decky_ig.domain.events import CurrencyChanged
from decky_ig.domain.market import Country, Currency, Market, SiteLanguage
from decky_ig.domain.ports import EventPublisher
from decky_ig.infrastructure.cef.account_source import CefAccountCurrency
from decky_ig.infrastructure.cef.client import CefScriptError, CefTab

SHOP = CefTab("https://www.instant-gaming.com/en/settings/", "ws://x")
STEAM = CefTab("https://store.steampowered.com/", "ws://y")


class Account:
    def __init__(self, *answers: str | None) -> None:
        self.answers = list(answers)
        self.calls = 0

    async def is_open(self) -> bool:
        return True

    async def read(self) -> str | None:
        self.calls += 1
        return self.answers.pop(0) if len(self.answers) > 1 else self.answers[0]


def _market(
    account: Account, clock: FakeClock, events: EventPublisher | None = None
) -> AccountMarket:
    return AccountMarket(
        FixedMarket(currency=Currency.EUR, language=SiteLanguage.FR),
        account,
        events,
        clock,
    )


def test_the_account_currency_wins_over_the_steam_one() -> None:
    market = _market(Account("GBP"), FakeClock())
    assert _run(market.current()) == Market(
        SiteLanguage.FR, Country.FRANCE, Currency.GBP
    )


def test_without_an_account_the_wrapped_market_is_unchanged() -> None:
    market = _market(Account(None), FakeClock())
    assert _run(market.current()) == Market(
        SiteLanguage.FR, Country.FRANCE, Currency.EUR
    )


def test_an_unsupported_account_currency_is_ignored() -> None:
    market = _market(Account("XYZ"), FakeClock())
    assert _run(market.current()).currency == "EUR"


def test_the_account_is_read_again_once_the_ttl_has_elapsed() -> None:
    clock, account = FakeClock(), Account("GBP", "CAD")
    market = _market(account, clock)
    _run(market.current())
    _run(market.current())
    assert account.calls == 1
    clock.advance(MARKET_TTL + timedelta(seconds=1))
    assert _run(market.current()).currency == "CAD"


def test_a_missing_account_is_retried_soon_and_the_last_one_is_kept() -> None:
    clock, account = FakeClock(), Account("GBP", None)
    market = _market(account, clock)
    _run(market.current())
    clock.advance(MARKET_TTL + timedelta(seconds=1))
    assert _run(market.current()).currency == "GBP"
    clock.advance(RETRY_DELAY + timedelta(seconds=1))
    _run(market.current())
    assert account.calls == 3


def _source(tabs: list[CefTab], reply: object) -> tuple[CefAccountCurrency, Client]:
    client = Client(tabs, reply)
    return CefAccountCurrency(client, Scripts()), client


def test_the_cef_source_reads_the_code_in_the_shop_tab() -> None:
    source, client = _source([STEAM, SHOP], "GBP")
    assert _run(source.read()) == "GBP"
    assert client.scripts == ["account"]


@pytest.mark.parametrize("reply", [None, "gbp", "GBPX", 3, {"a": 1}])
def test_the_cef_source_rejects_anything_but_a_code(reply: object) -> None:
    assert _run(_source([SHOP], reply)[0].read()) is None


def test_the_cef_source_needs_a_shop_tab() -> None:
    assert _run(_source([STEAM], "GBP")[0].read()) is None


@pytest.mark.parametrize(
    "error", [CefScriptError("x"), TimeoutError(), aiohttp.ClientError()]
)
def test_the_cef_source_swallows_transport_failures(error: Exception) -> None:
    assert _run(_source([SHOP], error)[0].read()) is None


class Heard:
    def __init__(self) -> None:
        self.events: list[object] = []

    def publish(self, event: object) -> None:
        self.events.append(event)


def test_a_currency_change_is_announced_once_per_change() -> None:
    clock, heard = FakeClock(), Heard()
    account = Account("GBP", "CAD")
    market = _market(account, clock, heard)
    for _ in range(2):
        _run(market.current())
    clock.advance(MARKET_TTL + timedelta(seconds=1))
    _run(market.current())
    assert heard.events == [
        CurrencyChanged(Currency.GBP),
        CurrencyChanged(Currency.CAD),
    ]
