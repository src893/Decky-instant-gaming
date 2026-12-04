import logging
import re
from itertools import islice
from typing import Protocol

from decky_ig.domain.models import PriceQuote
from decky_ig.infrastructure.instant_gaming.extraction.evidence import PageEvidence
from decky_ig.infrastructure.instant_gaming.extraction.price import (
    PRICE_PATTERNS,
    PatternPriceExtractor,
)
from decky_ig.infrastructure.instant_gaming.extraction.stock import (
    IN_STOCK_LABEL,
    RESTOCK_ALERT,
)

LOG = logging.getLogger(__name__)
MAX_HINTS = 3
MAX_CANDIDATES = 5
MAX_JSON = 700
HINT = re.compile(r".{0,50}(?:price|prix).{0,50}", re.IGNORECASE)
LD_JSON = re.compile(
    r"<script[^>]*application/ld\+json[^>]*>(.*?)</script>", re.IGNORECASE | re.DOTALL
)
STOCK_WORDS = ("OutOfStock", "InStock", "Hors stock", "SoldOut", "PreOrder")


class QuoteObserver(Protocol):
    def matched(self, url: str, page: PageEvidence, quote: PriceQuote) -> None: ...

    def missing(self, url: str, html: str) -> None: ...


def price_hints(html: str) -> list[str]:
    return [match.group(0) for match in islice(HINT.finditer(html), MAX_HINTS)]


def structured_data(html: str) -> str:
    match = LD_JSON.search(html)
    return "" if match is None else match.group(1).strip()[:MAX_JSON]


def stock_hints(html: str) -> list[str]:
    return [word for word in STOCK_WORDS if word.lower() in html.lower()]


def stock_signals(html: str) -> tuple[int, int]:
    return len(IN_STOCK_LABEL.findall(html)), len(RESTOCK_ALERT.findall(html))


def price_candidates(html: str) -> list[int]:
    found = (
        c for p in PRICE_PATTERNS for c in PatternPriceExtractor(p).candidates(html)
    )
    return list(islice(dict.fromkeys(found), MAX_CANDIDATES))


class LoggingQuoteObserver:
    def matched(self, url: str, page: PageEvidence, quote: PriceQuote) -> None:
        LOG.info(
            "matched %s | cents=%d | sold_out=%s | %s | signals=%s",
            url,
            quote.price.cents,
            not quote.in_stock,
            price_candidates(page.html),
            stock_signals(page.html),
        )

    def missing(self, url: str, html: str) -> None:
        LOG.info(
            "no price at %s | hints=%s | stock=%s | json-ld=%s",
            url,
            price_hints(html),
            stock_hints(html),
            structured_data(html),
        )
