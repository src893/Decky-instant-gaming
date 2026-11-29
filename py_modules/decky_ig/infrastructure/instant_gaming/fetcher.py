from http import HTTPStatus

import aiohttp

from decky_ig.domain.errors import ProviderUnavailableError
from decky_ig.infrastructure.http_session import LazySession
from decky_ig.infrastructure.instant_gaming.rate_limiter import RateLimiter
from decky_ig.infrastructure.instant_gaming.robots import RobotsPolicy

ROBOTS_URL = "https://www.instant-gaming.com/robots.txt"
USER_AGENT = "decky-instant-gaming/0.1 (Decky Loader plugin; wishlist prices)"


class HttpFetcher:
    def __init__(
        self, session: LazySession, limiter: RateLimiter, robots: RobotsPolicy
    ) -> None:
        self._session = session
        self._limiter = limiter
        self._robots = robots

    async def get_bytes(self, url: str) -> bytes | None:
        await self._ensure_robots()
        if not self._robots.allowed(url):
            message = f"blocked by robots.txt: {url}"
            raise ProviderUnavailableError(message)
        return await self._download(url)

    async def get_text(self, url: str) -> str | None:
        data = await self.get_bytes(url)
        return None if data is None else data.decode("utf-8", "replace")

    async def close(self) -> None:
        await self._session.close()

    async def _ensure_robots(self) -> None:
        if self._robots.loaded:
            return
        data = await self._download(ROBOTS_URL)
        if data is None:
            message = "robots.txt unavailable"
            raise ProviderUnavailableError(message)
        self._robots.load(data.decode("utf-8", "replace"))

    async def _download(self, url: str) -> bytes | None:
        await self._limiter.wait()
        try:
            async with self._session.get().get(url) as response:
                return await self._read(response)
        except (aiohttp.ClientError, TimeoutError) as error:
            message = f"request failed: {url}"
            raise ProviderUnavailableError(message) from error

    async def _read(self, response: aiohttp.ClientResponse) -> bytes | None:
        if response.status == HTTPStatus.NOT_FOUND:
            return None
        if response.status != HTTPStatus.OK:
            message = f"unexpected status {response.status}"
            raise ProviderUnavailableError(message)
        return await response.read()
