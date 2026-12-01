import re
from collections.abc import Sequence
from dataclasses import dataclass
from enum import Enum, auto
from typing import Protocol

from decky_ig.infrastructure.instant_gaming.extraction.evidence import PageEvidence

OUT_OF_STOCK = re.compile(
    r"availability[^>]{0,60}?(?:OutOfStock|SoldOut|Discontinued|out[ _]of[ _]stock)",
    re.IGNORECASE,
)
IN_STOCK_LABEL = re.compile(r"<span>\s*En stock\s*</span>", re.IGNORECASE)
RESTOCK_ALERT = re.compile(r"remise en stock", re.IGNORECASE)


class Availability(Enum):
    IN_STOCK = auto()
    SOLD_OUT = auto()
    UNKNOWN = auto()


class StockDetector(Protocol):
    def detect(self, page: PageEvidence) -> Availability: ...


@dataclass(frozen=True, slots=True)
class PatternDetector:
    pattern: re.Pattern[str]
    verdict: Availability

    def detect(self, page: PageEvidence) -> Availability:
        found = self.pattern.search(page.html) is not None
        return self.verdict if found else Availability.UNKNOWN


class ZeroPriceDetector:
    def detect(self, page: PageEvidence) -> Availability:
        sold_out = page.price_cents == 0
        return Availability.SOLD_OUT if sold_out else Availability.UNKNOWN


class StockChain:
    """Chain of responsibility: the first detector with a verdict wins."""

    def __init__(self, links: Sequence[StockDetector]) -> None:
        self._links = tuple(links)

    def detect(self, page: PageEvidence) -> Availability:
        verdicts = (link.detect(page) for link in self._links)
        return next(
            (v for v in verdicts if v is not Availability.UNKNOWN),
            Availability.UNKNOWN,
        )


def default_stock_chain() -> StockChain:
    return StockChain(
        [
            PatternDetector(IN_STOCK_LABEL, Availability.IN_STOCK),
            PatternDetector(RESTOCK_ALERT, Availability.SOLD_OUT),
            PatternDetector(OUT_OF_STOCK, Availability.SOLD_OUT),
            ZeroPriceDetector(),
        ]
    )
