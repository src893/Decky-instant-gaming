import asyncio
from typing import cast

import aiohttp
from tests.fakes import FakeSession, MemoryStore
from tests.fakes_http import FakeHttp, FakeResponse
from tests.test_account_market import SHOP, STEAM, _source
from tests.test_market import _run

from decky_ig.application.account_service import (
    ATTEMPTS,
    DELAY,
    AccountService,
)
from decky_ig.application.settings_service import SettingsService
from decky_ig.domain.settings import Settings
from decky_ig.infrastructure.cef.client import CefClient
from decky_ig.infrastructure.http_session import LazySession


class Sleeper:
    def __init__(self) -> None:
        self.delays: list[float] = []

    async def __call__(self, delay: float) -> None:
        self.delays.append(delay)


def _service(
    session: FakeSession, version: str = "1.0.0", sleep: Sleeper | None = None
) -> AccountService:
    settings = SettingsService(MemoryStore())
    return AccountService(session, settings, version, sleep or Sleeper())


def test_the_notice_shows_until_it_is_dismissed_for_this_version() -> None:
    service = _service(FakeSession())
    assert _run(service.status())["notice"] is True
    service.dismiss_notice()
    assert _run(service.status())["notice"] is False


def test_a_new_version_shows_the_notice_again() -> None:
    settings = SettingsService(MemoryStore())
    AccountService(FakeSession(), settings, "1.0.0").dismiss_notice()
    newer = AccountService(FakeSession(), settings, "1.1.0")
    assert _run(newer.status())["notice"] is True


def test_waiting_for_the_sign_in_closes_the_tab_once_the_account_is_read() -> None:
    session, sleeper = FakeSession(signs_in_after=3), Sleeper()
    status = _run(_service(session, sleep=sleeper).wait_for_sign_in())
    assert status["currency"] == "GBP"
    assert (session.refreshes, session.closed, sleeper.delays) == (3, 1, [DELAY] * 2)


def test_waiting_gives_up_without_closing_the_tab() -> None:
    session, sleeper = FakeSession(signs_in_after=10**6), Sleeper()
    status = _run(_service(session, sleep=sleeper).wait_for_sign_in())
    assert status["currency"] is None
    assert (session.refreshes, session.closed) == (ATTEMPTS, 0)


def test_settings_keep_the_notice_version() -> None:
    service = SettingsService(MemoryStore())
    service.update({"notice_version": "2.0.0"})
    assert service.current == Settings(notice_version="2.0.0")


def test_the_cef_source_closes_the_shop_tab_only() -> None:
    source, client = _source([STEAM, SHOP], "GBP")
    _run(source.close())
    assert client.closed == [SHOP]
    other, idle = _source([STEAM], "GBP")
    _run(other.close())
    assert idle.closed == []


def test_the_cef_client_closes_a_tab_through_its_target_id() -> None:
    http = FakeHttp({"b/json/close/ABC": FakeResponse()})
    client = CefClient(LazySession(lambda: _session(http)), "b")
    asyncio.run(client.close_tab(SHOP.__class__("u", "ws://h/devtools/page/ABC")))
    assert http.requests[0][0] == "b/json/close/ABC"


def test_closing_a_tab_swallows_transport_failures() -> None:
    http = FakeHttp({"b/json/close/ABC": aiohttp.ClientError()})
    client = CefClient(LazySession(lambda: _session(http)), "b")
    asyncio.run(client.close_tab(SHOP.__class__("u", "ws://h/devtools/page/ABC")))


def _session(http: FakeHttp) -> aiohttp.ClientSession:
    return cast(aiohttp.ClientSession, http)
