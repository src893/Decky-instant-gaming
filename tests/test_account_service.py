from tests.fakes import FakeSession, MemoryStore
from tests.test_account_market import SHOP, STEAM, _source
from tests.test_market import _run

from decky_ig.application.account_service import (
    ATTEMPTS,
    DELAY,
    AccountService,
)
from decky_ig.application.settings_service import SettingsService
from decky_ig.domain.settings import Settings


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


def test_waiting_for_the_sign_in_stops_once_the_account_is_read() -> None:
    session, sleeper = FakeSession(signs_in_after=3), Sleeper()
    status = _run(_service(session, sleep=sleeper).wait_for_sign_in())
    assert status["currency"] == "GBP"
    assert (session.refreshes, sleeper.delays) == (3, [DELAY] * 2)


def test_waiting_gives_up_after_the_attempts() -> None:
    session, sleeper = FakeSession(signs_in_after=10**6), Sleeper()
    status = _run(_service(session, sleep=sleeper).wait_for_sign_in())
    assert status["currency"] is None
    assert session.refreshes == ATTEMPTS


def test_settings_keep_the_notice_version() -> None:
    service = SettingsService(MemoryStore())
    service.update({"notice_version": "2.0.0"})
    assert service.current == Settings(notice_version="2.0.0")


def test_following_stops_as_soon_as_the_currency_changes() -> None:
    session = FakeSession(signs_in_after=2)
    status = _run(_service(session).follow())
    assert (status["currency"], session.refreshes) == ("GBP", 2)


def test_following_stops_once_the_page_has_been_left() -> None:
    session = FakeSession(signs_in_after=10**6, open_polls=3)
    _run(_service(session).follow())
    assert session.refreshes == 3


def test_following_waits_for_the_page_to_open_then_gives_up() -> None:
    session = FakeSession(open_polls=0)
    _run(_service(session).follow())
    assert (session.polls, session.refreshes) == (ATTEMPTS, 0)


def test_the_cef_source_knows_whether_the_shop_tab_is_open() -> None:
    assert _run(_source([STEAM, SHOP], "GBP")[0].is_open()) is True
    assert _run(_source([STEAM], "GBP")[0].is_open()) is False
