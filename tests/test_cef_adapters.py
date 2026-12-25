import asyncio
from collections.abc import Sequence
from typing import Any, cast

import aiohttp
import pytest
from tests.fakes_http import FakeCefHttp, FakeResponse, FakeSocket

from decky_ig.domain.models import PriceQuote
from decky_ig.domain.money import Money
from decky_ig.infrastructure.cef import scroll_scanner
from decky_ig.infrastructure.cef.client import CefClient, CefScriptError, CefTab
from decky_ig.infrastructure.cef.scripts import Script
from decky_ig.infrastructure.cef.wishlist_page import WishlistPage
from decky_ig.infrastructure.http_session import LazySession

BASE = "http://cef"
WISHLIST = CefTab("https://store.steampowered.com/wishlist/id/x", "ws://wishlist")
OTHER = CefTab("https://store.steampowered.com/app/1", "ws://other")


def _client(
    routes: dict[str, FakeResponse | Exception], replies: Sequence[dict[str, Any]]
) -> tuple[CefClient, FakeSocket]:
    socket = FakeSocket(replies)
    http = FakeCefHttp(routes, socket)
    return CefClient(
        LazySession(lambda: cast(aiohttp.ClientSession, http)), BASE
    ), socket


def _tabs_route(*items: dict[str, str]) -> dict[str, FakeResponse | Exception]:
    return {f"{BASE}/json": FakeResponse(payload=list(items))}


def test_client_lists_tabs_that_expose_a_debugger_socket() -> None:
    routes = _tabs_route({"url": "u1", "webSocketDebuggerUrl": "ws://1"}, {"url": "u2"})
    client, _ = _client(routes, [])
    assert asyncio.run(client.tabs()) == [CefTab("u1", "ws://1")]


def test_client_returns_no_tab_when_cef_is_unreachable() -> None:
    client, _ = _client({f"{BASE}/json": aiohttp.ClientError("down")}, [])
    assert asyncio.run(client.tabs()) == []


def test_client_skips_unrelated_messages_and_returns_the_value() -> None:
    replies: list[dict[str, Any]] = [
        {"method": "noise"},
        {"id": 1, "result": {"result": {"value": 42}}},
    ]
    client, socket = _client({}, replies)
    assert asyncio.run(client.evaluate(WISHLIST, "1+1")) == 42
    assert socket.sent[0]["params"]["expression"] == "1+1"
    assert socket.sent[0]["params"]["awaitPromise"] is True


def test_client_raises_when_the_script_throws() -> None:
    reply = {"id": 1, "result": {"exceptionDetails": {"text": "boom"}}}
    client, _ = _client({}, [reply])
    with pytest.raises(CefScriptError, match="boom"):
        asyncio.run(client.evaluate(WISHLIST, "throw"))


def test_client_closes_its_session() -> None:
    client, _ = _client({}, [])
    client._session.get()
    asyncio.run(client.close())


class FakeScripts:
    def build(self, script: Script, payload: object = None) -> str:
        return f"{script}|{payload}"


class FakePort:
    def __init__(self, tabs: list[CefTab], answers: dict[str, object]) -> None:
        self._tabs = tabs
        self.answers = answers
        self.expressions: list[str] = []

    async def tabs(self) -> list[CefTab]:
        return self._tabs

    async def evaluate(self, _tab: CefTab, expression: str) -> object:
        self.expressions.append(expression)
        return self.answers.get(expression.split("|", maxsplit=1)[0])


def _page(
    tabs: list[CefTab], answers: dict[str, object]
) -> tuple[WishlistPage, FakePort]:
    port = FakePort(tabs, answers)
    return WishlistPage(port, FakeScripts(), "data:logo"), port


def test_page_without_a_wishlist_tab_does_nothing() -> None:
    page, port = _page([OTHER], {})
    assert asyncio.run(page.read_games()) is None
    assert asyncio.run(page.read_all_games()) is None
    assert asyncio.run(page.take_refresh_requests()) == []
    assert asyncio.run(page.dump_price_block()) == ""
    asyncio.run(page.render({1: PriceQuote("u", Money(100, "EUR"))}))
    assert port.expressions == []


def test_page_reads_the_visible_games() -> None:
    rows = [{"appId": 1, "title": "A"}, {"appId": 2, "title": ""}]
    report = {"rows": rows, "badged": [1]}
    page, _ = _page([WISHLIST], {str(Script.EXTRACT): report})
    assert [g.title for g in asyncio.run(page.read_games()) or []] == ["A"]


def _renders(port: FakePort) -> int:
    return sum(e.startswith(str(Script.RENDER)) for e in port.expressions)


def test_page_skips_a_redraw_that_would_change_nothing() -> None:
    row = {"appId": 7, "title": "T"}
    page, port = _page([WISHLIST], {str(Script.EXTRACT): {"rows": [row]}})
    quotes = {7: PriceQuote("u", Money(100, "EUR"))}
    asyncio.run(page.read_games())
    asyncio.run(page.render(quotes))
    port.answers[str(Script.EXTRACT)] = {"rows": [row], "badged": [7]}
    asyncio.run(page.read_games())
    asyncio.run(page.render(quotes))
    assert _renders(port) == 1


def test_page_redraws_when_a_price_changes_or_a_badge_disappears() -> None:
    row = {"appId": 7, "title": "T"}
    report = {"rows": [row], "badged": [7]}
    page, port = _page([WISHLIST], {str(Script.EXTRACT): report})
    asyncio.run(page.read_games())
    asyncio.run(page.render({7: PriceQuote("u", Money(100, "EUR"))}))
    asyncio.run(page.render({7: PriceQuote("u", Money(200, "EUR"))}))
    port.answers[str(Script.EXTRACT)] = {"rows": [row], "badged": []}
    asyncio.run(page.read_games())
    asyncio.run(page.render({7: PriceQuote("u", Money(200, "EUR"))}))
    assert _renders(port) == 3


def test_page_ignores_a_malformed_report() -> None:
    page, _ = _page([WISHLIST], {str(Script.EXTRACT): "oops"})
    assert asyncio.run(page.read_games()) == []


@pytest.mark.parametrize(
    ("answer", "expected"), [(["3", 4], [3, 4]), ("nope", []), (None, [])]
)
def test_page_takes_refresh_requests(answer: object, expected: list[int]) -> None:
    page, _ = _page([WISHLIST], {str(Script.TAKE_REFRESH): answer})
    assert asyncio.run(page.take_refresh_requests()) == expected


def test_page_renders_prices_with_the_logo() -> None:
    page, port = _page([WISHLIST], {})
    asyncio.run(page.render({7: PriceQuote("u", Money(1999, "EUR"), in_stock=False)}))
    assert "data:logo" in port.expressions[0]
    assert "19,99" in port.expressions[0]


def test_page_marks_a_game_without_offer_as_unavailable() -> None:
    page, port = _page([WISHLIST], {})
    asyncio.run(page.render({7: None}))
    assert "'unavailable': True" in port.expressions[0]


def test_page_dumps_the_price_block_as_json() -> None:
    page, _ = _page([WISHLIST], {str(Script.DUMP): {"a": "é"}})
    assert asyncio.run(page.dump_price_block()) == '{"a": "é"}'


def test_page_scans_the_whole_wishlist(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(scroll_scanner, "SCAN_PAUSE", 0)
    monkeypatch.setattr(scroll_scanner, "IDLE_STEPS", 1)
    step = {"rows": [{"appId": 5, "title": "Five"}], "atEnd": True, "height": 9}
    page, _ = _page([WISHLIST], {str(Script.SCAN_STEP): step})
    games = asyncio.run(page.read_all_games()) or []
    assert [g.app_id for g in games] == [5]


def test_page_reads_the_wishlist_from_userdata_without_scrolling() -> None:
    page, port = _page([WISHLIST], {str(Script.WISHLIST): [5, 7, 5, True, "x", -1]})
    games = asyncio.run(page.read_all_games()) or []
    assert [(g.app_id, g.title) for g in games] == [(5, ""), (7, "")]
    assert all(Script.SCAN_BEGIN not in e for e in port.expressions)


@pytest.mark.parametrize("answer", [None, [], "nope"])
def test_page_scrolls_when_userdata_gives_nothing(
    monkeypatch: pytest.MonkeyPatch, answer: object
) -> None:
    monkeypatch.setattr(scroll_scanner, "SCAN_PAUSE", 0)
    monkeypatch.setattr(scroll_scanner, "IDLE_STEPS", 1)
    step = {"rows": [{"appId": 5, "title": "Five"}], "atEnd": True, "height": 9}
    answers = {str(Script.WISHLIST): answer, str(Script.SCAN_STEP): step}
    page, _ = _page([WISHLIST], answers)
    games = asyncio.run(page.read_all_games()) or []
    assert [(g.app_id, g.title) for g in games] == [(5, "Five")]


class _FailingUserdata(FakePort):
    async def evaluate(self, tab: CefTab, expression: str) -> object:
        if expression.startswith(str(Script.WISHLIST)):
            message = "boom"
            raise CefScriptError(message)
        return await super().evaluate(tab, expression)


def test_page_scrolls_when_the_userdata_request_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(scroll_scanner, "SCAN_PAUSE", 0)
    monkeypatch.setattr(scroll_scanner, "IDLE_STEPS", 1)
    step = {"rows": [{"appId": 5, "title": "Five"}], "atEnd": True, "height": 9}
    port = _FailingUserdata([WISHLIST], {str(Script.SCAN_STEP): step})
    page = WishlistPage(port, FakeScripts(), "data:logo")
    assert [g.app_id for g in asyncio.run(page.read_all_games()) or []] == [5]
