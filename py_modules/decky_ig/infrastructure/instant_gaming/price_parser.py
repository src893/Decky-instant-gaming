import re
from enum import Enum, auto
from itertools import islice

CENTS_PER_UNIT = 100
MAX_HINTS = 3
MAX_CANDIDATES = 5
AMOUNT = r"(\d+)(?:[.,](\d{1,2}))?"
PRICE_PATTERNS = (
    re.compile(rf'itemprop="price"\s+content="{AMOUNT}'),
    re.compile(rf'product:price:amount"\s+content="{AMOUNT}'),
    re.compile(rf'og:price:amount"\s+content="{AMOUNT}'),
    re.compile(rf'"price"\s*:\s*"?{AMOUNT}'),
)
HINT = re.compile(r".{0,50}(?:price|prix).{0,50}", re.IGNORECASE)
LD_JSON = re.compile(
    r"<script[^>]*application/ld\+json[^>]*>(.*?)</script>", re.IGNORECASE | re.DOTALL
)
MAX_JSON = 700
OUT_OF_STOCK = re.compile(
    r"availability[^>]{0,60}?(?:OutOfStock|SoldOut|Discontinued|out[ _]of[ _]stock)",
    re.IGNORECASE,
)
IN_STOCK_LABEL = re.compile(r"<span>\s*En stock\s*</span>", re.IGNORECASE)
RESTOCK_ALERT = re.compile(r"remise en stock", re.IGNORECASE)
STOCK_WORDS = ("OutOfStock", "InStock", "Hors stock", "SoldOut", "PreOrder")


def _to_cents(whole: str, fraction: str | None) -> int:
    return int(whole) * CENTS_PER_UNIT + int((fraction or "").ljust(2, "0"))


def parse_price_cents(html: str) -> int | None:
    for pattern in PRICE_PATTERNS:
        match = pattern.search(html)
        if match is not None:
            return _to_cents(match.group(1), match.group(2))
    return None


def price_hints(html: str) -> list[str]:
    return [match.group(0) for match in islice(HINT.finditer(html), MAX_HINTS)]


def structured_data(html: str) -> str:
    match = LD_JSON.search(html)
    return "" if match is None else match.group(1).strip()[:MAX_JSON]


def stock_hints(html: str) -> list[str]:
    return [word for word in STOCK_WORDS if word.lower() in html.lower()]


def stock_signals(html: str) -> tuple[int, int]:
    return len(IN_STOCK_LABEL.findall(html)), len(RESTOCK_ALERT.findall(html))


class Availability(Enum):
    IN_STOCK = auto()
    SOLD_OUT = auto()
    UNKNOWN = auto()


def listed_availability(html: str) -> Availability:
    in_stock, restock_alerts = stock_signals(html)
    if in_stock:
        return Availability.IN_STOCK
    return Availability.SOLD_OUT if restock_alerts else Availability.UNKNOWN


def price_candidates(html: str) -> list[int]:
    found = (m for p in PRICE_PATTERNS for m in p.finditer(html))
    cents = dict.fromkeys(_to_cents(m.group(1), m.group(2)) for m in found)
    return list(islice(cents, MAX_CANDIDATES))


def is_out_of_stock(html: str) -> bool:
    return OUT_OF_STOCK.search(html) is not None
