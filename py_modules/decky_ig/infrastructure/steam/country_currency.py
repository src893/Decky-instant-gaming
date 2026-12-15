import re

from decky_ig.infrastructure.http_session import LazySession
from decky_ig.infrastructure.instant_gaming.rate_limiter import RateLimiter
from decky_ig.infrastructure.steam.app_names import APP_DETAILS
from decky_ig.infrastructure.steam.json_api import get_json

REFERENCE_APP = 220  # a game that Steam sells everywhere
ISO_CODE = re.compile(r"[A-Z]{3}")


def _currency_of(payload: object) -> str | None:
    entry = payload.get(str(REFERENCE_APP)) if isinstance(payload, dict) else None
    data = entry.get("data") if isinstance(entry, dict) else None
    overview = data.get("price_overview") if isinstance(data, dict) else None
    code = overview.get("currency") if isinstance(overview, dict) else None
    return code if isinstance(code, str) and ISO_CODE.fullmatch(code) else None


class SteamCountryCurrency:
    """Asks Steam which currency it prices the reference game in, per country."""

    def __init__(self, session: LazySession, limiter: RateLimiter) -> None:
        self._session = session
        self._limiter = limiter
        self._known: dict[str, str | None] = {}

    async def currency_of(self, country: str) -> str | None:
        if country not in self._known:
            await self._limiter.wait()
            params = {
                "appids": str(REFERENCE_APP),
                "cc": country,
                "filters": "price_overview",
            }
            payload = await get_json(self._session, APP_DETAILS, params, country)
            self._known[country] = _currency_of(payload)
        return self._known[country]
