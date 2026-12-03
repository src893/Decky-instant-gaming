import asyncio
import zlib
from datetime import timedelta
from typing import cast

import aiohttp
import pytest
from tests.fakes import FakeClock
from tests.fakes_http import FakeHttp, FakeResponse

from decky_ig.domain.errors import ProviderUnavailableError
from decky_ig.infrastructure.http_limits import gunzip_limited, read_limited
from decky_ig.infrastructure.http_session import LazySession
from decky_ig.infrastructure.instant_gaming.fetcher import (
    PROJECT_URL,
    HttpFetcher,
    user_agent,
)
from decky_ig.infrastructure.instant_gaming.rate_limiter import RateLimiter
from decky_ig.infrastructure.instant_gaming.robots import RobotsPolicy
from decky_ig.infrastructure.instant_gaming.transport import ROBOTS_URL

HOST = "https://www.instant-gaming.com"
PAGE = f"{HOST}/fr/1-acheter-x/"
OTHER = f"{HOST}/fr/2-acheter-y/"


def _fetcher(
    routes: dict[str, FakeResponse], clock: FakeClock | None = None
) -> tuple[HttpFetcher, FakeHttp]:
    http = FakeHttp({ROBOTS_URL: FakeResponse(body=b"User-agent: *\n"), **routes})
    session = LazySession(lambda: cast(aiohttp.ClientSession, http))
    robots = RobotsPolicy("agent/1.0", clock or FakeClock())
    return HttpFetcher(session, RateLimiter(0), robots), http


def _read(response: FakeResponse, limit: int) -> bytes:
    return asyncio.run(read_limited(cast(aiohttp.ClientResponse, response), limit))


def test_a_declared_size_over_the_limit_is_refused_early() -> None:
    with pytest.raises(ProviderUnavailableError, match="too large"):
        _read(FakeResponse(body=b"x" * 10), 5)


def test_a_body_that_outgrows_the_limit_is_refused_while_streaming() -> None:
    response = FakeResponse(body=b"x" * 200_000)
    response.content_length = None
    with pytest.raises(ProviderUnavailableError, match="too large"):
        _read(response, 100_000)
    assert _read(FakeResponse(body=b"ok"), 10) == b"ok"


def test_gunzip_refuses_a_decompression_bomb() -> None:
    packed = zlib.compressobj(wbits=zlib.MAX_WBITS | 16)
    data = packed.compress(b"0" * 1_000_000) + packed.flush()
    assert len(data) < 5_000
    assert gunzip_limited(data, 2_000_000) == b"0" * 1_000_000
    with pytest.raises(ProviderUnavailableError, match="too large"):
        gunzip_limited(data, 1_000)
    with pytest.raises(ProviderUnavailableError, match="invalid"):
        gunzip_limited(b"not gzip")


@pytest.mark.parametrize(
    "url", ["https://evil.example/x", "http://www.instant-gaming.com/x"]
)
def test_only_https_pages_of_the_allowed_host_are_fetched(url: str) -> None:
    fetcher, http = _fetcher({})
    with pytest.raises(ProviderUnavailableError, match="host not allowed"):
        asyncio.run(fetcher.get_bytes(url))
    assert all(called == ROBOTS_URL for called, _ in http.requests)


def test_redirects_are_followed_within_the_allowed_host() -> None:
    moved = FakeResponse(301, headers={"Location": "/fr/2-acheter-y/"})
    fetcher, http = _fetcher({PAGE: moved, OTHER: FakeResponse(body=b"final")})
    assert asyncio.run(fetcher.get_bytes(PAGE)) == b"final"
    assert all(options == {"allow_redirects": False} for _, options in http.requests)


def test_a_redirect_to_another_host_is_refused() -> None:
    moved = FakeResponse(302, headers={"Location": "https://evil.example/x"})
    fetcher, _ = _fetcher({PAGE: moved})
    with pytest.raises(ProviderUnavailableError, match="host not allowed"):
        asyncio.run(fetcher.get_bytes(PAGE))


def test_a_redirect_loop_ends_in_an_error() -> None:
    loop = FakeResponse(301, headers={"Location": PAGE})
    fetcher, _ = _fetcher({PAGE: loop})
    with pytest.raises(ProviderUnavailableError, match="unexpected status"):
        asyncio.run(fetcher.get_bytes(PAGE))


def test_robots_txt_is_reloaded_after_a_day() -> None:
    clock = FakeClock()
    fetcher, http = _fetcher({PAGE: FakeResponse(body=b"x")}, clock)
    asyncio.run(fetcher.get_bytes(PAGE))
    asyncio.run(fetcher.get_bytes(PAGE))
    clock.advance(timedelta(hours=25))
    asyncio.run(fetcher.get_bytes(PAGE))
    assert [u for u, _ in http.requests].count(ROBOTS_URL) == 2


def test_the_user_agent_names_the_version_and_the_project() -> None:
    agent = user_agent("1.2.3")
    assert agent.startswith("decky-instant-gaming/1.2.3 ")
    assert PROJECT_URL in agent
