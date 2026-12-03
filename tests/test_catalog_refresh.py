import asyncio
from datetime import timedelta
from pathlib import Path

from tests.fakes import FakeFetcher

from decky_ig.infrastructure.instant_gaming.catalog import SitemapCatalog
from decky_ig.infrastructure.instant_gaming.sitemap import SITEMAP_URL, SitemapReader
from decky_ig.infrastructure.sqlite.catalog_store import SqliteCatalogStore
from decky_ig.infrastructure.sqlite.database import Database

PRODUCT = (
    "https://www.instant-gaming.com/fr/8863-acheter-"
    "cities-skylines-ii-pc-jeu-steam-europe-us-canada/"
)


class Tap:
    def __init__(self, sink: list[bool]) -> None:
        self.sink = sink

    def publish(self, _event: object) -> None:
        self.sink.append(True)


def _catalog(tmp_path: Path, refreshed: list[bool]) -> SitemapCatalog:
    fetcher = FakeFetcher({SITEMAP_URL: f"<loc>{PRODUCT}</loc>"})
    store = SqliteCatalogStore(Database(tmp_path / "db.sqlite3"), 1)
    return SitemapCatalog(
        SitemapReader(fetcher),
        store,
        timedelta(days=7),
        events=Tap(refreshed),
    )


def test_catalog_finds_a_game_with_a_regional_suffix(tmp_path: Path) -> None:
    catalog = _catalog(tmp_path, [])
    assert asyncio.run(catalog.find("citiesskylinesii")) == PRODUCT


def test_refresh_notifies_once_and_is_not_repeated(tmp_path: Path) -> None:
    refreshed: list[bool] = []
    catalog = _catalog(tmp_path, refreshed)

    async def lookups() -> None:
        await catalog.find("citiesskylinesii")
        await catalog.find("citiesskylinesii")

    asyncio.run(lookups())
    assert refreshed == [True]
