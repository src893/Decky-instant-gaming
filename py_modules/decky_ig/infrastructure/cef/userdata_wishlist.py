import logging

import aiohttp

from decky_ig.domain.models import GameRef
from decky_ig.infrastructure.cef.client import CefScriptError, CefTab
from decky_ig.infrastructure.cef.contracts import ScriptRunner, ScriptSource
from decky_ig.infrastructure.cef.scripts import Script

LOG = logging.getLogger(__name__)


class UserdataWishlist:
    """The whole wishlist in one request, without scrolling the page.

    Steam only gives app ids there: the games carry no title, so they are
    matched through their English name.
    """

    def __init__(self, client: ScriptRunner, scripts: ScriptSource) -> None:
        self._client = client
        self._scripts = scripts

    async def read(self, tab: CefTab) -> list[GameRef] | None:
        try:
            ids = await self._client.evaluate(tab, self._scripts.build(Script.WISHLIST))
        except (CefScriptError, aiohttp.ClientError, TimeoutError):
            return None
        if not isinstance(ids, list) or not ids:
            return None
        LOG.info("wishlist: %d games from userdata", len(ids))
        return [GameRef(app_id, "") for app_id in dict.fromkeys(ids) if _is_id(app_id)]


def _is_id(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value > 0
