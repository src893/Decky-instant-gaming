from decky_ig.domain.models import PriceQuote
from decky_ig.domain.money import DEFAULT_CURRENCY
from decky_ig.infrastructure.instant_gaming.extraction.currency import PageConverter
from decky_ig.infrastructure.instant_gaming.extraction.diagnostics import (
    LoggingQuoteObserver,
    QuoteObserver,
)
from decky_ig.infrastructure.instant_gaming.extraction.evidence import PageEvidence
from decky_ig.infrastructure.instant_gaming.extraction.price import (
    PriceExtractor,
    default_price_chain,
)
from decky_ig.infrastructure.instant_gaming.extraction.stock import (
    Availability,
    StockDetector,
    default_stock_chain,
)


class QuoteBuilder:
    def __init__(
        self,
        prices: PriceExtractor,
        stock: StockDetector,
        observer: QuoteObserver,
        converter: PageConverter | None = None,
    ) -> None:
        self._prices = prices
        self._stock = stock
        self._observer = observer
        self._converter = converter or PageConverter()

    def build(
        self, url: str, html: str, currency: str = DEFAULT_CURRENCY
    ) -> PriceQuote | None:
        price = self._prices.extract(html)
        page = PageEvidence(html, price)
        sold_out = self._stock.detect(page) is Availability.SOLD_OUT
        if not sold_out and not price:
            self._observer.missing(url, html)
            return None
        quote = PriceQuote(
            url, self._converter.to(html, price or 0, currency), not sold_out
        )
        self._observer.matched(url, page, quote)
        return quote


def default_quote_builder() -> QuoteBuilder:
    return QuoteBuilder(
        default_price_chain(), default_stock_chain(), LoggingQuoteObserver()
    )
