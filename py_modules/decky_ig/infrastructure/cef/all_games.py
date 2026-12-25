from decky_ig.domain.models import GameRef
from decky_ig.infrastructure.cef.client import CefTab
from decky_ig.infrastructure.cef.contracts import ScriptRunner, ScriptSource
from decky_ig.infrastructure.cef.scroll_scanner import ScrollScanner
from decky_ig.infrastructure.cef.userdata_wishlist import UserdataWishlist


class AllGames:
    """Reads the whole wishlist: Steam's userdata first, scrolling as a fallback."""

    def __init__(self, client: ScriptRunner, scripts: ScriptSource) -> None:
        self._userdata = UserdataWishlist(client, scripts)
        self._scroll = ScrollScanner(client, scripts)

    async def read(self, tab: CefTab) -> list[GameRef]:
        return await self._userdata.read(tab) or await self._scroll.scan(tab)
