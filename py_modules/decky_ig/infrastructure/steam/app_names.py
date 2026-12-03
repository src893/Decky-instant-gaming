import json

import aiohttp

from decky_ig.domain.errors import ProviderUnavailableError
from decky_ig.infrastructure.http_limits import read_limited
from decky_ig.infrastructure.http_session import LazySession
from decky_ig.infrastructure.instant_gaming.rate_limiter import RateLimiter

APP_DETAILS = "https://store.steampowered.com/api/appdetails"
MAX_JSON = 1024 * 1024
OK = 200


def _name_of(payload: object, app_id: int) -> str | None:
    entry = payload.get(str(app_id)) if isinstance(payload, dict) else None
    data = (
        entry.get("data") if isinstance(entry, dict) and entry.get("success") else None
    )
    name = data.get("name") if isinstance(data, dict) else None
    return name.strip() or None if isinstance(name, str) else None


class SteamAppNames:
    """Canonical English name of an app, whatever language the wishlist shows."""

    def __init__(self, session: LazySession, limiter: RateLimiter) -> None:
        self._session = session
        self._limiter = limiter

    async def english_name(self, app_id: int) -> str | None:
        await self._limiter.wait()
        return _name_of(await self._fetch(app_id), app_id)

    async def _fetch(self, app_id: int) -> object:
        params = {"appids": str(app_id), "l": "english", "filters": "basic"}
        try:
            async with self._session.get().get(APP_DETAILS, params=params) as r:
                if r.status != OK:
                    message = f"steam answered {r.status}"
                    raise ProviderUnavailableError(message)
                return json.loads(await read_limited(r, MAX_JSON))
        except (aiohttp.ClientError, TimeoutError, ValueError) as error:
            message = f"steam request failed for {app_id}"
            raise ProviderUnavailableError(message) from error
