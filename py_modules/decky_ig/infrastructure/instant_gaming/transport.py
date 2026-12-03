from dataclasses import dataclass
from http import HTTPStatus
from urllib.parse import urlsplit

import aiohttp

from decky_ig.domain.errors import ProviderUnavailableError
from decky_ig.infrastructure.http_limits import read_limited
from decky_ig.infrastructure.http_session import LazySession
from decky_ig.infrastructure.instant_gaming.rate_limiter import RateLimiter
from decky_ig.infrastructure.instant_gaming.robots import RobotsPolicy

ROBOTS_URL = "https://www.instant-gaming.com/robots.txt"
ALLOWED_HOSTS = frozenset({"www.instant-gaming.com"})


@dataclass(frozen=True, slots=True)
class Reply:
    status: int
    body: bytes = b""
    location: str | None = None


class HttpTransport:
    """One paced GET without redirects and with a bounded body."""

    def __init__(self, session: LazySession, limiter: RateLimiter) -> None:
        self._session = session
        self._limiter = limiter

    async def request(self, url: str) -> Reply:
        await self._limiter.wait()
        try:
            async with self._session.get().get(url, allow_redirects=False) as r:
                body = await read_limited(r) if r.status == HTTPStatus.OK else b""
                return Reply(r.status, body, r.headers.get("Location"))
        except (aiohttp.ClientError, TimeoutError) as error:
            message = f"request failed: {url}"
            raise ProviderUnavailableError(message) from error

    async def close(self) -> None:
        await self._session.close()


class RobotsGate:
    """Only lets through https URLs of the allowed hosts that robots.txt permits."""

    def __init__(
        self,
        transport: HttpTransport,
        policy: RobotsPolicy,
        hosts: frozenset[str] = ALLOWED_HOSTS,
    ) -> None:
        self._transport = transport
        self._policy = policy
        self._hosts = hosts

    async def vet(self, url: str) -> None:
        await self._ensure_rules()
        parts = urlsplit(url)
        if parts.scheme != "https" or parts.hostname not in self._hosts:
            message = f"host not allowed: {url}"
            raise ProviderUnavailableError(message)
        if not self._policy.allowed(url):
            message = f"blocked by robots.txt: {url}"
            raise ProviderUnavailableError(message)

    async def _ensure_rules(self) -> None:
        if self._policy.loaded:
            return
        reply = await self._transport.request(ROBOTS_URL)
        if reply.status == HTTPStatus.OK:
            self._policy.load(reply.body.decode("utf-8", "replace"))
        elif HTTPStatus.BAD_REQUEST <= reply.status < HTTPStatus.INTERNAL_SERVER_ERROR:
            self._policy.load("")
        else:
            message = f"robots.txt unavailable: {reply.status}"
            raise ProviderUnavailableError(message)
