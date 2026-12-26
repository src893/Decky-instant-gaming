import json
import re
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Protocol

CENT_DIGITS = 2
CENTS_PER_UNIT: int = 10**CENT_DIGITS
AMOUNT = r"(\d+)(?:[.,](\d{1,2}))?"
PRICE_PATTERNS = (
    re.compile(rf'itemprop="price"\s+content="{AMOUNT}'),
    re.compile(rf'product:price:amount"\s+content="{AMOUNT}'),
    re.compile(rf'og:price:amount"\s+content="{AMOUNT}'),
    re.compile(rf'"price"\s*:\s*"?{AMOUNT}'),
)


LD_JSON = re.compile(
    r"<script[^>]*application/ld\+json[^>]*>(.*?)</script>", re.IGNORECASE | re.DOTALL
)


class PriceExtractor(Protocol):
    def extract(self, html: str) -> int | None: ...


def to_cents(whole: str, fraction: str | None) -> int:
    return int(whole) * CENTS_PER_UNIT + int((fraction or "").ljust(CENT_DIGITS, "0"))


@dataclass(frozen=True, slots=True)
class PatternPriceExtractor:
    pattern: re.Pattern[str]

    def extract(self, html: str) -> int | None:
        return next(self.candidates(html), None)

    def candidates(self, html: str) -> Iterator[int]:
        for match in self.pattern.finditer(html):
            yield to_cents(*match.groups())


def _walk(node: object) -> Iterator[object]:
    """Every `offers.price` value of a decoded JSON-LD document."""
    if isinstance(node, list):
        for item in node:
            yield from _walk(item)
    elif isinstance(node, dict):
        yield from _offer_prices(node.get("offers"))
        yield from _walk(node.get("@graph"))


def _offer_prices(offers: object) -> Iterator[object]:
    for offer in offers if isinstance(offers, list) else [offers]:
        if isinstance(offer, dict) and "price" in offer:
            yield offer["price"]


def _cents(value: object) -> int | None:
    try:
        euros = Decimal(str(value))
    except InvalidOperation:
        return None
    return int(euros * CENTS_PER_UNIT) if euros >= 0 else None


class JsonLdPriceExtractor:
    """Reads the price from structured data, the least fragile source."""

    def extract(self, html: str) -> int | None:
        for block in LD_JSON.findall(html):
            try:
                document = json.loads(block)
            except ValueError:
                continue
            cents = self._first_price(document)
            if cents is not None:
                return cents
        return None

    @staticmethod
    def _first_price(document: object) -> int | None:
        return next((c for c in map(_cents, _walk(document)) if c is not None), None)


class PriceChain:
    """Chain of responsibility: the first link that finds a price wins."""

    def __init__(self, links: Sequence[PriceExtractor]) -> None:
        self._links = tuple(links)

    def extract(self, html: str) -> int | None:
        found = (link.extract(html) for link in self._links)
        return next((cents for cents in found if cents is not None), None)


def default_price_chain() -> PriceChain:
    patterns = [PatternPriceExtractor(p) for p in PRICE_PATTERNS]
    return PriceChain([JsonLdPriceExtractor(), *patterns])
