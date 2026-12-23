import json
import re
from decimal import Decimal, InvalidOperation

from decky_ig.domain.currency import convert
from decky_ig.domain.market import Currency
from decky_ig.domain.money import Money

PAGE_CURRENCY = re.compile(r'itemprop="priceCurrency"\s+content="([A-Z]{3})"')
ASSUMED_CURRENCY = Currency.EUR  # Instant Gaming prices (and rates) are euro-based
RATES_MARKER = "window.currencies = "
DECODER = json.JSONDecoder()


def page_currency(html: str) -> str:
    """The currency the page prices in (Instant Gaming picks it from the IP)."""
    match = PAGE_CURRENCY.search(html)
    return match.group(1) if match else ASSUMED_CURRENCY


def _rate(entry: object) -> Decimal | None:
    text = entry.get("tx") if isinstance(entry, dict) else None
    try:
        rate = Decimal(str(text))
    except InvalidOperation:
        return None
    return rate if rate > 0 else None


def page_rates(html: str) -> dict[str, Decimal]:
    """The page's own exchange rates (all against the euro), empty when unreadable."""
    start = html.find(RATES_MARKER)
    if start < 0:
        return {}
    try:
        table, _ = DECODER.raw_decode(html, start + len(RATES_MARKER))
    except ValueError:
        return {}
    if not isinstance(table, dict):
        return {}
    pairs = ((code, _rate(entry)) for code, entry in table.items())
    return {code: rate for code, rate in pairs if rate is not None}


class PageConverter:
    """Expresses a page price in the player's currency with the page's own rates."""

    def to(self, html: str, cents: int, target: str) -> Money:
        money = Money(cents, page_currency(html))
        return convert(money, target, page_rates(html))
