import json
from collections.abc import Iterator, Sequence

from decky_ig.domain.market import SteamLanguage
from decky_ig.infrastructure.http_session import LazySession
from decky_ig.infrastructure.instant_gaming.rate_limiter import RateLimiter
from decky_ig.infrastructure.steam.json_api import get_json

GET_ITEMS = "https://api.steampowered.com/IStoreBrowseService/GetItems/v1/"
CHUNK_SIZE = 50
CONTEXT = {"language": SteamLanguage.ENGLISH, "country_code": "US"}


def _chunks(app_ids: Sequence[int]) -> Iterator[list[int]]:
    for start in range(0, len(app_ids), CHUNK_SIZE):
        yield list(app_ids[start : start + CHUNK_SIZE])


def _query(app_ids: list[int]) -> dict[str, str]:
    request = {
        "ids": [{"appid": app_id} for app_id in app_ids],
        "context": CONTEXT,
        "data_request": {},
    }
    return {"input_json": json.dumps(request, separators=(",", ":"))}


def _items(payload: object) -> list[dict[str, object]]:
    response = payload.get("response") if isinstance(payload, dict) else None
    items = response.get("store_items") if isinstance(response, dict) else None
    return [item for item in items if isinstance(item, dict)] if items else []


def _named(item: dict[str, object]) -> tuple[int, str | None] | None:
    app_id = item.get("appid", item.get("id"))
    if not isinstance(app_id, int) or isinstance(app_id, bool):
        return None
    name = item.get("name")
    return app_id, (name.strip() or None if isinstance(name, str) else None)


class SteamBatchNames:
    """English names of many apps per request (the store browse service)."""

    def __init__(self, session: LazySession, limiter: RateLimiter) -> None:
        self._session = session
        self._limiter = limiter

    async def english_names(self, app_ids: Sequence[int]) -> dict[int, str | None]:
        found: dict[int, str | None] = {}
        for chunk in _chunks(app_ids):
            await self._limiter.wait()
            payload = await get_json(
                self._session, GET_ITEMS, _query(chunk), f"{len(chunk)} apps"
            )
            found.update(pair for item in _items(payload) if (pair := _named(item)))
        return found
