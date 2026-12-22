import json

from decky_ig.domain.models import GameRef, Offers, PriceQuote
from decky_ig.infrastructure.cef.client import CefTab
from decky_ig.infrastructure.cef.contracts import CefPort, ScriptSource
from decky_ig.infrastructure.cef.rows import to_games
from decky_ig.infrastructure.cef.scripts import Script
from decky_ig.infrastructure.cef.scroll_scanner import ScrollScanner

WISHLIST_MARKER = "store.steampowered.com/wishlist"


def _to_entry(quote: PriceQuote | None) -> dict[str, object]:
    if quote is None:
        return {"text": "", "inStock": False, "unavailable": True}
    return {"text": quote.price.format(), "inStock": quote.in_stock}


class _Memo:
    """What the page showed last, to skip redraws that would change nothing."""

    def __init__(self) -> None:
        self.badged: set[int] = set()
        self.drawn = ""

    def observe(self, report: object) -> object:
        if not isinstance(report, dict):
            self.badged = set()
            return None
        ids = report.get("badged")
        self.badged = {i for i in ids or [] if isinstance(i, int)}
        return report.get("rows")

    def is_current(self, signature: str, shown: set[int]) -> bool:
        return signature == self.drawn and shown == self.badged


class WishlistPage:
    def __init__(self, client: CefPort, scripts: ScriptSource, logo: str) -> None:
        self._client = client
        self._scripts = scripts
        self._logo = logo
        self._scroll = ScrollScanner(client, scripts)
        self._memo = _Memo()

    async def read_games(self) -> list[GameRef] | None:
        tab = await self._tab()
        if tab is None:
            return None
        report = await self._client.evaluate(tab, self._scripts.build(Script.EXTRACT))
        return to_games(self._memo.observe(report))

    async def read_all_games(self) -> list[GameRef] | None:
        tab = await self._tab()
        return None if tab is None else await self._scroll.scan(tab)

    async def take_refresh_requests(self) -> list[int]:
        tab = await self._tab()
        if tab is None:
            return []
        ids = await self._client.evaluate(tab, self._scripts.build(Script.TAKE_REFRESH))
        return [int(i) for i in ids] if isinstance(ids, list) else []

    async def render(self, quotes: Offers) -> None:
        prices = {str(i): _to_entry(q) for i, q in quotes.items()}
        signature = json.dumps(prices, sort_keys=True)
        if self._memo.is_current(signature, set(quotes)):
            return
        tab = await self._tab()
        if tab is None:
            return
        payload = {"logo": self._logo, "prices": prices}
        script = self._scripts.build(Script.RENDER, payload)
        await self._client.evaluate(tab, script)
        self._memo.drawn = signature

    async def dump_price_block(self) -> str:
        tab = await self._tab()
        if tab is None:
            return ""
        report = await self._client.evaluate(tab, self._scripts.build(Script.DUMP))
        return json.dumps(report, ensure_ascii=False)

    async def _tab(self) -> CefTab | None:
        tabs = await self._client.tabs()
        return next((t for t in tabs if WISHLIST_MARKER in t.url), None)
