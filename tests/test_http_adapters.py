import asyncio
import time
from typing import cast

import aiohttp
import pytest
from tests.fakes_http import FakeHttp, FakeResponse

from decky_ig.domain.errors import ProviderUnavailableError
from decky_ig.infrastructure.http_session import LazySession
from decky_ig.infrastructure.instant_gaming.fetcher import HttpFetcher
from decky_ig.infrastructure.instant_gaming.rate_limiter import RateLimiter
from decky_ig.infrastructure.instant_gaming.robots import RobotsPolicy
from decky_ig.infrastructure.instant_gaming.transport import ROBOTS_URL

PAGE = "https://www.instant-gaming.com/fr/1-acheter-x/"
ROBOTS = FakeResponse(body=b"User-agent: *\nDisallow: /private\n")


def _fetcher(
    routes: dict[str, FakeResponse | Exception],
) -> tuple[HttpFetcher, FakeHttp]:
    http = FakeHttp({ROBOTS_URL: ROBOTS, **routes})
    session = LazySession(lambda: cast(aiohttp.ClientSession, http))
    return HttpFetcher(session, RateLimiter(0), RobotsPolicy("agent/1.0")), http


def test_rate_limiter_spaces_consecutive_calls() -> None:
    async def two_calls() -> float:
        limiter = RateLimiter(0.05)
        start = time.monotonic()
        await limiter.wait()
        await limiter.wait()
        return time.monotonic() - start

    assert asyncio.run(two_calls()) >= 0.045


def test_lazy_session_is_created_once_and_closed_once() -> None:
    http = FakeHttp({})
    created: list[int] = []

    def factory() -> aiohttp.ClientSession:
        created.append(1)
        return cast(aiohttp.ClientSession, http)

    session = LazySession(factory)
    assert session.get() is session.get()
    asyncio.run(session.close())
    asyncio.run(session.close())
    assert created == [1]
    assert http.closed


def test_fetcher_reads_a_page_once_robots_allow_it() -> None:
    fetcher, _ = _fetcher({PAGE: FakeResponse(body="café".encode())})
    assert asyncio.run(fetcher.get_bytes(PAGE)) == "café".encode()
    assert asyncio.run(fetcher.get_text(PAGE)) == "café"


def test_fetcher_maps_a_missing_page_to_none() -> None:
    fetcher, _ = _fetcher({})
    assert asyncio.run(fetcher.get_bytes(PAGE)) is None
    assert asyncio.run(fetcher.get_text(PAGE)) is None


@pytest.mark.parametrize(
    "route",
    [FakeResponse(500), aiohttp.ClientError("boom"), TimeoutError()],
)
def test_fetcher_reports_failures_as_provider_unavailable(
    route: FakeResponse | Exception,
) -> None:
    fetcher, _ = _fetcher({PAGE: route})
    with pytest.raises(ProviderUnavailableError):
        asyncio.run(fetcher.get_bytes(PAGE))


def test_fetcher_respects_robots_txt() -> None:
    fetcher, _ = _fetcher({})
    blocked = "https://www.instant-gaming.com/private/page"
    with pytest.raises(ProviderUnavailableError, match="robots"):
        asyncio.run(fetcher.get_bytes(blocked))


def test_fetcher_treats_a_missing_robots_txt_as_allow_all() -> None:
    fetcher, http = _fetcher({PAGE: FakeResponse(body=b"x")})
    http.routes[ROBOTS_URL] = FakeResponse(404)
    assert asyncio.run(fetcher.get_bytes(PAGE)) == b"x"


def test_fetcher_stops_when_robots_txt_cannot_be_trusted() -> None:
    fetcher, http = _fetcher({})
    http.routes[ROBOTS_URL] = FakeResponse(503)
    with pytest.raises(ProviderUnavailableError, match="robots"):
        asyncio.run(fetcher.get_bytes(PAGE))


def test_fetcher_closes_its_session() -> None:
    fetcher, http = _fetcher({PAGE: FakeResponse(body=b"x")})
    asyncio.run(fetcher.get_bytes(PAGE))
    asyncio.run(fetcher.close())
    assert http.closed
