import asyncio

import pytest
from tests.fakes import FixedMarket

from decky_ig.domain.models import GameRef, PriceQuote
from decky_ig.domain.title import bridge_key, candidate_keys
from decky_ig.infrastructure.instant_gaming.extraction.evidence import PageEvidence
from decky_ig.infrastructure.instant_gaming.extraction.stock import (
    Availability,
    default_stock_chain,
)
from decky_ig.infrastructure.instant_gaming.provider import InstantGamingProvider

URL = "https://www.instant-gaming.com/fr/1-acheter-some-game-pc-jeu-steam/"
SOLD_OUT = '{"availability": "https://schema.org/OutOfStock"}'
IN_STOCK = '{"availability": "https://schema.org/InStock"}'


class FakeCatalog:
    async def find(self, name_key: str) -> str | None:
        return URL if name_key == "somegame" else None

    async def near(self, _name_key: str) -> list[str]:
        return []


class FakePage:
    def __init__(self, html: str) -> None:
        self.html = html

    async def get_text(self, _url: str) -> str:
        return self.html


def _find(html: str) -> PriceQuote | None:
    provider = InstantGamingProvider(FakeCatalog(), FakePage(html), FixedMarket())
    return asyncio.run(provider.find(GameRef(1, "Some Game")))


@pytest.mark.parametrize(
    ("html", "expected"),
    [(SOLD_OUT, True), (IN_STOCK, False), ("<html></html>", False)],
)
def test_out_of_stock_detection(html: str, *, expected: bool) -> None:
    verdict = default_stock_chain().detect(PageEvidence(html, None))
    assert (verdict is Availability.SOLD_OUT) is expected


def test_zero_price_is_reported_as_out_of_stock() -> None:
    quote = _find('{"price": "0.00"}')
    assert quote is not None
    assert quote.in_stock is False


def test_out_of_stock_page_without_price_still_yields_a_quote() -> None:
    quote = _find(SOLD_OUT)
    assert quote is not None
    assert (quote.price.cents, quote.in_stock) == (0, False)


def test_priced_page_in_stock() -> None:
    quote = _find('{"price": "14.99"}' + IN_STOCK)
    assert quote is not None
    assert (quote.price.cents, quote.in_stock) == (1499, True)


def test_edition_suffix_is_a_fallback_key() -> None:
    keys = candidate_keys("Gamedec - Definitive Edition")
    assert keys == ["gamedecdefinitiveedition", "gamedec", "gamedecdefinitiveeditionvr"]
    assert candidate_keys("Hades II") == ["hadesii", "hades2", "hadesiivr"]


ALERT = "Recevoir un e-mail lors de la remise en stock"
SPAN = "<span> En stock </span>"
FILTER = '{"label":"Cacher les produits hors stock","value":"instock"}'


def test_restock_alert_means_sold_out_even_with_a_price() -> None:
    quote = _find(f'{FILTER} {{"price": "28.34"}} {ALERT}')
    assert quote is not None
    assert (quote.price.cents, quote.in_stock) == (2834, False)


def test_in_stock_span_means_in_stock_despite_the_filter_menu() -> None:
    quote = _find(f'{FILTER} {{"price": "6.59"}} {SPAN}')
    assert quote is not None
    assert (quote.price.cents, quote.in_stock) == (659, True)


def test_in_stock_span_wins_over_other_editions_alerts() -> None:
    quote = _find(f'{{"price": "9.19"}} {SPAN} {ALERT}')
    assert quote is not None
    assert quote.in_stock is True


def test_sold_out_page_without_a_parsable_price_still_yields_a_quote() -> None:
    quote = _find(f'{{"price": "0.00"}} {ALERT}')
    assert quote is not None
    assert (quote.price.cents, quote.in_stock) == (0, False)


def test_filter_menu_alone_says_nothing_about_stock() -> None:
    quote = _find(f'{FILTER} {{"price": "6.59"}}')
    assert quote is not None
    assert quote.in_stock is True


def test_in_stock_page_without_any_price_yields_nothing() -> None:
    assert _find(SPAN) is None


def test_subtitle_bridges_a_longer_catalog_name() -> None:
    near = [
        "shadowtacticsbladesoftheshogun",
        "shadowtacticsbladesoftheshogunaikoschoice",
    ]
    assert bridge_key("shadowtacticsaikoschoice", near) == near[1]


def test_bridge_needs_a_single_unambiguous_candidate() -> None:
    assert bridge_key("crashbandicoot4itsabouttime", ["crashbandicoot5"]) is None
    twins = ["serieslonggamealphabetaedition", "seriesotherthingalphabetaedition"]
    assert bridge_key("seriesalphabetaedition", twins) is None
