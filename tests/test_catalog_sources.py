import asyncio

import pytest
from tests.fakes import FakeFetcher

from decky_ig.infrastructure.instant_gaming.extraction.diagnostics import price_hints
from decky_ig.infrastructure.instant_gaming.sitemap import (
    SITEMAP_URL,
    SitemapReader,
)
from decky_ig.infrastructure.instant_gaming.slugs import SlugParser

BASE = "https://www.instant-gaming.com"


def _loc(url: str) -> str:
    image = "<image:image><image:loc>x</image:loc></image:image>"
    return f"<url><loc>{url}</loc>{image}</url>"


@pytest.mark.parametrize(
    ("path", "key"),
    [
        ("18-acheter-dark-souls-prepare-to-die-pc-jeu-steam", "darksoulspreparetodie"),
        ("14-acheter-borderlands-2-pc-mac-steam", "borderlands2"),
        ("37-acheter-postal-iii-pc-jeu-steam", "postaliii"),
        ("99-telecharger-some-game-pc-jeu-steam-europe", "somegame"),
    ],
)
def test_real_steam_urls_are_recognised(path: str, key: str) -> None:
    entry = SlugParser().parse(f"{BASE}/fr/{path}/")
    assert entry is not None
    assert entry.name_key == key


@pytest.mark.parametrize(
    "path",
    [
        "17-acheter-crysis-2-maximum-edition-pc-ea-app",
        "1-acheter-xbox-game-pass-essential-12-mois-xbox-one-pc-microsoft-store",
    ],
)
def test_non_steam_urls_are_ignored(path: str) -> None:
    assert SlugParser().parse(f"{BASE}/fr/{path}/") is None


INDEX_NAMES = (
    "sitemap_ig_blog_fr",
    "sitemap_ig_products_fr",
    "sitemap_ig_products_fr_2",
    "sitemap_ig_products_en",
)


def _index() -> str:
    entries = (
        f"<sitemap><loc>{BASE}/{name}.xml</loc></sitemap>" for name in INDEX_NAMES
    )
    return "".join(entries)


def _fetcher() -> FakeFetcher:
    pages = {
        SITEMAP_URL: _index(),
        f"{BASE}/sitemap_ig_products_fr.xml": _loc("a"),
        f"{BASE}/sitemap_ig_products_fr_2.xml": _loc("b"),
    }
    return FakeFetcher(pages)


def test_reader_follows_only_french_product_sitemaps() -> None:
    fetcher = _fetcher()
    urls = asyncio.run(SitemapReader(fetcher).page_urls())
    assert urls == ["a", "b"]
    assert len(fetcher.calls) == 3


def test_price_hints_show_context_around_prices() -> None:
    hints = price_hints('<div class="x">prix: 14,99</div>')
    assert len(hints) == 1
    assert "14,99" in hints[0]
