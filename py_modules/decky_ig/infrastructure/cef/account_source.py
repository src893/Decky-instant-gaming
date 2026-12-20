import re

import aiohttp

from decky_ig.infrastructure.cef.client import CefScriptError, CefTab
from decky_ig.infrastructure.cef.contracts import CefPort, ScriptSource
from decky_ig.infrastructure.cef.scripts import Script

SITE_MARKER = "www.instant-gaming.com"
CODE = re.compile(r"[A-Z]{3}")


class CefAccountCurrency:
    """Reads the currency chosen in the player's Instant Gaming account.

    Only the three-letter code leaves the page: no cookie, no personal data.
    """

    def __init__(self, client: CefPort, scripts: ScriptSource) -> None:
        self._client = client
        self._scripts = scripts

    async def read(self) -> str | None:
        tab = await self._tab()
        if tab is None:
            return None
        try:
            code = await self._client.evaluate(tab, self._scripts.build(Script.ACCOUNT))
        except (CefScriptError, aiohttp.ClientError, TimeoutError):
            return None
        return code if isinstance(code, str) and CODE.fullmatch(code) else None

    async def is_open(self) -> bool:
        return await self._tab() is not None

    async def _run(self, tab: CefTab, script: Script) -> object:
        try:
            return await self._client.evaluate(tab, self._scripts.build(script))
        except (CefScriptError, aiohttp.ClientError, TimeoutError):
            return None

    async def _tab(self) -> CefTab | None:
        tabs = await self._client.tabs()
        return next((tab for tab in tabs if SITE_MARKER in tab.url), None)
