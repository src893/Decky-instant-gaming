import re
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from typing import Protocol

CENTS_PER_UNIT = 100
AMOUNT = r"(\d+)(?:[.,](\d{1,2}))?"
PRICE_PATTERNS = (
    re.compile(rf'itemprop="price"\s+content="{AMOUNT}'),
    re.compile(rf'product:price:amount"\s+content="{AMOUNT}'),
    re.compile(rf'og:price:amount"\s+content="{AMOUNT}'),
    re.compile(rf'"price"\s*:\s*"?{AMOUNT}'),
)


class PriceExtractor(Protocol):
    def extract(self, html: str) -> int | None: ...


def to_cents(whole: str, fraction: str | None) -> int:
    return int(whole) * CENTS_PER_UNIT + int((fraction or "").ljust(2, "0"))


@dataclass(frozen=True, slots=True)
class PatternPriceExtractor:
    pattern: re.Pattern[str]

    def extract(self, html: str) -> int | None:
        return next(self.candidates(html), None)

    def candidates(self, html: str) -> Iterator[int]:
        for match in self.pattern.finditer(html):
            yield to_cents(match.group(1), match.group(2))


class PriceChain:
    """Chain of responsibility: the first link that finds a price wins."""

    def __init__(self, links: Sequence[PriceExtractor]) -> None:
        self._links = tuple(links)

    def extract(self, html: str) -> int | None:
        found = (link.extract(html) for link in self._links)
        return next((cents for cents in found if cents is not None), None)


def default_price_chain() -> PriceChain:
    return PriceChain([PatternPriceExtractor(p) for p in PRICE_PATTERNS])
