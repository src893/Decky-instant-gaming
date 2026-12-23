import asyncio

import pytest
from tests.fakes import FixedMarket

from decky_ig.domain.market import DEFAULT_MARKET, SiteLanguage
from decky_ig.domain.models import GameRef
from decky_ig.infrastructure.instant_gaming.locale import localize
from decky_ig.infrastructure.instant_gaming.provider import InstantGamingProvider

URL = "https://www.instant-gaming.com/fr/4824-acheter-elden-ring-pc-steam/"


class Catalog:
    async def find(self, name_key: str) -> str | None:
        return URL if name_key == "eldenring" else None

    async def near(self, _name_key: str) -> list[str]:
        return []


class Pages:
    def __init__(self) -> None:
        self.asked: list[str] = []

    async def get_text(self, url: str) -> str:
        self.asked.append(url)
        return '<meta itemprop="price" content="10.00">'


@pytest.mark.parametrize(
    "language", [SiteLanguage.EN, SiteLanguage.DE, SiteLanguage.PL, SiteLanguage.FR]
)
def test_localize_swaps_the_language_segment(language: SiteLanguage) -> None:
    result = localize(URL, language)
    assert result == URL.replace("/fr/", f"/{language}/")


def test_localize_leaves_other_urls_alone() -> None:
    other = "https://www.instant-gaming.com/sitemap_ig.xml"
    assert localize(other, SiteLanguage.EN) == other


def test_fetches_in_the_players_language_and_keeps_the_canonical_url() -> None:
    pages = Pages()
    provider = InstantGamingProvider(
        Catalog(), pages, market=FixedMarket(language=SiteLanguage.DE)
    )
    quote = asyncio.run(provider.find(GameRef(1, "Elden Ring")))
    assert pages.asked == [URL.replace("/fr/", "/de/")]
    assert quote is not None
    assert quote.url == URL


def test_pages_are_in_english_until_the_market_is_known() -> None:
    pages = Pages()
    asyncio.run(
        InstantGamingProvider(
            Catalog(), pages, FixedMarket(language=DEFAULT_MARKET.language)
        ).find(GameRef(1, "Elden Ring"))
    )
    assert pages.asked == [localize(URL, DEFAULT_MARKET.language)]
    assert "/en/" in pages.asked[0]
