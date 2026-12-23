import re

import aiohttp

from decky_ig.domain.market import SteamLanguage, SteamLocale
from decky_ig.infrastructure.cef.client import CefScriptError, CefTab
from decky_ig.infrastructure.cef.contracts import CefPort, ScriptSource
from decky_ig.infrastructure.cef.scripts import Script

STORE_MARKER = "store.steampowered.com"
COUNTRY = re.compile(r"[A-Z]{2}")
DEFAULT_LANGUAGE = SteamLanguage.ENGLISH


def _to_locale(report: object) -> SteamLocale | None:
    if not isinstance(report, dict):
        return None
    country = report.get("country")
    language = report.get("language")
    if not isinstance(country, str) or not COUNTRY.fullmatch(country):
        return None
    return SteamLocale(
        country, language if isinstance(language, str) else DEFAULT_LANGUAGE
    )


class CefMarketSource:
    """Reads the player's country and language from any open Steam store tab."""

    def __init__(self, client: CefPort, scripts: ScriptSource) -> None:
        self._client = client
        self._scripts = scripts

    async def read(self) -> SteamLocale | None:
        tab = await self._tab()
        if tab is None:
            return None
        try:
            report = await self._client.evaluate(
                tab, self._scripts.build(Script.MARKET)
            )
        except (CefScriptError, aiohttp.ClientError, TimeoutError):
            return None
        return _to_locale(report)

    async def _tab(self) -> CefTab | None:
        tabs = await self._client.tabs()
        return next((tab for tab in tabs if STORE_MARKER in tab.url), None)
