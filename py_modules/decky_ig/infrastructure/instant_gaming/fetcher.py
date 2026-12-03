from http import HTTPStatus
from urllib.parse import urljoin

from decky_ig.domain.errors import ProviderUnavailableError
from decky_ig.infrastructure.http_session import LazySession
from decky_ig.infrastructure.instant_gaming.rate_limiter import RateLimiter
from decky_ig.infrastructure.instant_gaming.robots import RobotsPolicy
from decky_ig.infrastructure.instant_gaming.transport import (
    ALLOWED_HOSTS,
    HttpTransport,
    Reply,
    RobotsGate,
)

PROJECT_URL = "https://github.com/src893/Decky-instant-gaming"
MAX_REDIRECTS = 3
REDIRECTS = frozenset(
    {
        HTTPStatus.MOVED_PERMANENTLY,
        HTTPStatus.FOUND,
        HTTPStatus.SEE_OTHER,
        HTTPStatus.TEMPORARY_REDIRECT,
        HTTPStatus.PERMANENT_REDIRECT,
    }
)


def user_agent(version: str) -> str:
    return f"decky-instant-gaming/{version} (Decky Loader plugin; +{PROJECT_URL})"


class HttpFetcher:
    """Polite client: robots.txt, one host, bounded bodies, vetted redirects."""

    def __init__(
        self,
        session: LazySession,
        limiter: RateLimiter,
        robots: RobotsPolicy,
        hosts: frozenset[str] = ALLOWED_HOSTS,
    ) -> None:
        self._transport = HttpTransport(session, limiter)
        self._gate = RobotsGate(self._transport, robots, hosts)

    async def get_bytes(self, url: str) -> bytes | None:
        reply = await self._follow(url, MAX_REDIRECTS)
        if reply.status == HTTPStatus.NOT_FOUND:
            return None
        if reply.status != HTTPStatus.OK:
            message = f"unexpected status {reply.status}"
            raise ProviderUnavailableError(message)
        return reply.body

    async def get_text(self, url: str) -> str | None:
        data = await self.get_bytes(url)
        return None if data is None else data.decode("utf-8", "replace")

    async def close(self) -> None:
        await self._transport.close()

    async def _follow(self, url: str, hops: int) -> Reply:
        await self._gate.vet(url)
        reply = await self._transport.request(url)
        if reply.status in REDIRECTS and reply.location and hops > 0:
            return await self._follow(urljoin(url, reply.location), hops - 1)
        return reply
