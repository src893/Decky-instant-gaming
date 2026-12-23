from decky_ig.domain.market import SteamLanguage
from decky_ig.infrastructure.http_session import LazySession
from decky_ig.infrastructure.instant_gaming.rate_limiter import RateLimiter
from decky_ig.infrastructure.steam.json_api import get_json

APP_DETAILS = "https://store.steampowered.com/api/appdetails"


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
        params = {"appids": str(app_id), "l": SteamLanguage.ENGLISH, "filters": "basic"}
        payload = await get_json(self._session, APP_DETAILS, params, str(app_id))
        return _name_of(payload, app_id)
