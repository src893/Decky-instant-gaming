import re

from decky_ig.domain.models import PriceQuote
from decky_ig.infrastructure.instant_gaming.extraction.evidence import PageEvidence
from decky_ig.infrastructure.instant_gaming.extraction.price import (
    AMOUNT,
    PatternPriceExtractor,
    PriceChain,
)
from decky_ig.infrastructure.instant_gaming.extraction.quote_builder import (
    QuoteBuilder,
)
from decky_ig.infrastructure.instant_gaming.extraction.stock import (
    Availability,
    PatternDetector,
    StockChain,
    ZeroPriceDetector,
)

FIRST = PatternPriceExtractor(re.compile(rf"a={AMOUNT}"))
SECOND = PatternPriceExtractor(re.compile(rf"b={AMOUNT}"))


class RecordingObserver:
    def __init__(self) -> None:
        self.events: list[str] = []

    def matched(self, _url: str, page: PageEvidence, quote: PriceQuote) -> None:
        self.events.append(f"matched:{quote.price.cents}:{page.price_cents}")

    def missing(self, url: str, _html: str) -> None:
        self.events.append(f"missing:{url}")


def test_price_chain_uses_the_first_link_that_matches() -> None:
    chain = PriceChain([FIRST, SECOND])
    assert chain.extract("b=2 a=1") == 100
    assert chain.extract("b=2") == 200
    assert chain.extract("nothing") is None


def test_price_chain_keeps_a_zero_price() -> None:
    assert (
        PriceChain([PatternPriceExtractor(re.compile(rf"p={AMOUNT}"))]).extract("p=0")
        == 0
    )


def test_price_extractor_lists_every_candidate() -> None:
    assert list(FIRST.candidates("a=1 a=2")) == [100, 200]


def test_stock_chain_prefers_earlier_detectors() -> None:
    low = PatternDetector(re.compile("x"), Availability.IN_STOCK)
    high = PatternDetector(re.compile("x"), Availability.SOLD_OUT)
    page = PageEvidence("x", None)
    assert StockChain([low, high]).detect(page) is Availability.IN_STOCK
    assert StockChain([high, low]).detect(page) is Availability.SOLD_OUT
    assert StockChain([]).detect(page) is Availability.UNKNOWN


def test_zero_price_detector_only_fires_on_a_zero_price() -> None:
    assert ZeroPriceDetector().detect(PageEvidence("", 0)) is Availability.SOLD_OUT
    assert ZeroPriceDetector().detect(PageEvidence("", None)) is Availability.UNKNOWN
    assert ZeroPriceDetector().detect(PageEvidence("", 5)) is Availability.UNKNOWN


def test_builder_reports_to_its_observer_instead_of_logging() -> None:
    observer = RecordingObserver()
    stock = StockChain([ZeroPriceDetector()])
    builder = QuoteBuilder(PriceChain([FIRST]), stock, observer)
    assert builder.build("u1", "a=5", "EUR") is not None
    assert builder.build("u2", "nothing", "EUR") is None
    assert observer.events == ["matched:500:500", "missing:u2"]
