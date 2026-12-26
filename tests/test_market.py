import asyncio
import json
from collections.abc import Coroutine
from datetime import timedelta
from typing import Any, TypeVar, cast

import aiohttp
import pytest
from tests.fakes import FakeClock
from tests.fakes_http import FakeHttp, FakeResponse

from decky_ig.application.market_resolver import (
    CurrencyChain,
    MarketResolver,
    StaticCurrencies,
)
from decky_ig.application.policies import MARKET_TTL, RETRY_DELAY
from decky_ig.domain.errors import ProviderUnavailableError
from decky_ig.domain.market import (
    DEFAULT_MARKET,
    Country,
    Currency,
    Market,
    SiteLanguage,
    SteamLocale,
    effective_currency,
    known_country,
    site_language,
    supported_currency,
)
from decky_ig.infrastructure.cef.client import CefScriptError, CefTab
from decky_ig.infrastructure.cef.market_source import CefMarketSource
from decky_ig.infrastructure.cef.scripts import Script
from decky_ig.infrastructure.http_session import LazySession
from decky_ig.infrastructure.instant_gaming.rate_limiter import RateLimiter
from decky_ig.infrastructure.steam.app_names import APP_DETAILS
from decky_ig.infrastructure.steam.country_currency import SteamCountryCurrency

T = TypeVar("T")


class Source:
    def __init__(self, *answers: SteamLocale | Exception | None) -> None:
        self.answers = list(answers)
        self.calls = 0

    async def read(self) -> SteamLocale | None:
        self.calls += 1
        answer = self.answers.pop(0) if len(self.answers) > 1 else self.answers[0]
        if isinstance(answer, Exception):
            raise answer
        return answer


class Currencies:
    def __init__(self, code: str | Exception | None) -> None:
        self.code = code

    async def currency_of(self, country: str) -> str | None:  # noqa: ARG002
        if isinstance(self.code, Exception):
            raise self.code
        return self.code


def _run(coro: Coroutine[object, object, T]) -> T:
    return asyncio.run(coro)


def test_site_language_maps_steam_names_and_falls_back() -> None:
    assert site_language("French") == "fr"
    assert site_language("latam") == "es"
    assert site_language("klingon") == "en"


def test_effective_currency_falls_back_to_dollars() -> None:
    assert effective_currency("GBP") == "GBP"
    assert effective_currency("JPY") == "USD"
    assert effective_currency(None) == "USD"


def test_static_currencies_know_the_measured_countries() -> None:
    table = StaticCurrencies()
    assert _run(table.currency_of("FR")) == "EUR"
    assert _run(table.currency_of("XX")) is None


def test_chain_stops_at_the_first_link_that_knows() -> None:
    chain = CurrencyChain(Currencies(None), Currencies("CAD"), Currencies("EUR"))
    assert _run(chain.currency_of("CA")) == "CAD"
    assert _run(CurrencyChain(Currencies(None)).currency_of("CA")) is None


def _resolver(
    source: Source, code: str | Exception | None, clock: FakeClock
) -> MarketResolver:
    return MarketResolver(source, Currencies(code), clock)


def test_resolver_reads_and_caches_until_the_ttl() -> None:
    clock = FakeClock()
    source = Source(SteamLocale("CA", "english"))
    resolver = _resolver(source, "CAD", clock)
    assert _run(resolver.current()) == Market(
        SiteLanguage.EN, Country.CANADA, Currency.CAD
    )
    _run(resolver.current())
    assert source.calls == 1
    clock.advance(MARKET_TTL + timedelta(seconds=1))
    _run(resolver.current())
    assert source.calls == 2


def test_resolver_uses_dollars_for_an_unsupported_currency() -> None:
    resolver = _resolver(Source(SteamLocale("JP", "japanese")), "JPY", FakeClock())
    assert _run(resolver.current()) == Market(
        SiteLanguage.EN, Country.JAPAN, Currency.USD
    )


@pytest.mark.parametrize("failure", [None, ProviderUnavailableError("x")])
def test_resolver_keeps_the_default_and_retries_soon(failure: object) -> None:
    clock = FakeClock()
    source = Source(cast(Any, failure))
    resolver = _resolver(source, "EUR", clock)
    assert _run(resolver.current()) == DEFAULT_MARKET
    clock.advance(RETRY_DELAY + timedelta(seconds=1))
    _run(resolver.current())
    assert source.calls == 2


def test_resolver_does_not_store_dollars_when_the_currency_lookup_fails() -> None:
    resolver = _resolver(
        Source(SteamLocale("CA", "english")), ProviderUnavailableError("x"), FakeClock()
    )
    assert _run(resolver.current()) == DEFAULT_MARKET


class Client:
    def __init__(self, tabs: list[CefTab], reply: object) -> None:
        self._tabs = tabs
        self.reply = reply
        self.scripts: list[str] = []

    async def tabs(self) -> list[CefTab]:
        return self._tabs

    async def evaluate(self, tab: CefTab, expression: str) -> object:  # noqa: ARG002
        if isinstance(self.reply, Exception):
            raise self.reply
        self.scripts.append(expression)
        return self.reply


class Scripts:
    def build(self, script: Script, payload: object = None) -> str:  # noqa: ARG002
        return script.value


STORE = CefTab("https://store.steampowered.com/app/10", "ws://x")


def _source(client: Client) -> CefMarketSource:
    return CefMarketSource(client, Scripts())


def test_cef_source_reads_a_valid_report() -> None:
    client = Client([STORE], {"country": "FR", "language": "french"})
    assert _run(_source(client).read()) == SteamLocale("FR", "french")
    assert client.scripts == ["market"]


def test_cef_source_defaults_the_language() -> None:
    client = Client([STORE], {"country": "FR", "language": None})
    assert _run(_source(client).read()) == SteamLocale("FR", "english")


@pytest.mark.parametrize("reply", [None, "x", {"country": "fr"}, {"country": 3}])
def test_cef_source_rejects_bad_reports(reply: object) -> None:
    assert _run(_source(Client([STORE], reply)).read()) is None


def test_cef_source_needs_a_store_tab() -> None:
    other = CefTab("https://example.com", "ws://y")
    assert _run(_source(Client([other], {"country": "FR"})).read()) is None


@pytest.mark.parametrize(
    "error", [CefScriptError("x"), TimeoutError(), aiohttp.ClientError()]
)
def test_cef_source_swallows_transport_failures(error: Exception) -> None:
    assert _run(_source(Client([STORE], error)).read()) is None


def _probe(payload: object) -> tuple[SteamCountryCurrency, FakeHttp]:
    http = FakeHttp({APP_DETAILS: FakeResponse(body=json.dumps(payload).encode())})
    session = LazySession(lambda: cast(aiohttp.ClientSession, http))
    return SteamCountryCurrency(session, RateLimiter(0)), http


def test_probe_reads_the_currency_and_memoises_it() -> None:
    body = {"220": {"success": True, "data": {"price_overview": {"currency": "NZD"}}}}
    probe, http = _probe(body)
    assert _run(probe.currency_of("NZ")) == "NZD"
    _run(probe.currency_of("NZ"))
    assert len(http.requests) == 1


@pytest.mark.parametrize(
    "body",
    [
        [],
        {"220": 1},
        {"220": {"data": []}},
        {"220": {"data": {"price_overview": {"currency": "eur"}}}},
    ],
)
def test_probe_ignores_malformed_answers(body: object) -> None:
    assert _run(_probe(body)[0].currency_of("NZ")) is None


def test_resolver_logs_the_first_read_even_when_it_equals_the_default(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level("INFO")
    resolver = _resolver(Source(SteamLocale("FR", "english")), "EUR", FakeClock())
    assert _run(resolver.current()) == Market(
        SiteLanguage.EN, Country.FRANCE, Currency.EUR
    )
    assert "market: Market(language='en', country='FR', currency='EUR')" in caplog.text


def test_resolver_logs_when_the_market_cannot_be_read(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level("INFO")
    _run(_resolver(Source(None), "EUR", FakeClock()).current())
    assert "market: not readable" in caplog.text


def test_the_fallback_market_claims_no_country() -> None:
    assert Market(SiteLanguage.EN, None, Currency.USD) == DEFAULT_MARKET


@pytest.mark.parametrize("code", [None, "", "JPY", "XYZ"])
def test_a_currency_the_site_lacks_is_not_supported(code: str | None) -> None:
    assert supported_currency(code) is None
    assert effective_currency(code) is Currency.USD


def test_a_country_outside_the_table_is_kept_out_of_the_market() -> None:
    resolver = _resolver(Source(SteamLocale("KR", "english")), "KRW", FakeClock())
    assert _run(resolver.current()) == Market(SiteLanguage.EN, None, Currency.USD)
    assert known_country("KR") is None
    assert known_country("FR") is Country.FRANCE
