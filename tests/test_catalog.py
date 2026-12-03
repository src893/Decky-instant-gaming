import asyncio
from datetime import timedelta
from pathlib import Path

from tests.fakes import FakeClock

from decky_ig.infrastructure.instant_gaming.catalog import SitemapCatalog
from decky_ig.infrastructure.sqlite.catalog_store import SqliteCatalogStore
from decky_ig.infrastructure.sqlite.database import Database

URL = "https://www.instant-gaming.com/fr/99-acheter-some-game-pc-jeu-steam-europe/"


class FakeReader:
    def __init__(self) -> None:
        self.reads = 0

    async def page_urls(self) -> list[str]:
        self.reads += 1
        return [URL]


class Tap:
    def __init__(self, sink: list[int]) -> None:
        self.sink = sink

    def publish(self, _event: object) -> None:
        self.sink.append(1)


def _catalog(
    database: Database, reader: FakeReader, notified: list[int], version: int = 1
) -> SitemapCatalog:
    store = SqliteCatalogStore(database, version)
    return SitemapCatalog(
        reader,
        store,
        timedelta(days=7),
        FakeClock(),
        events=Tap(notified),
    )


def test_first_lookup_downloads_and_notifies(tmp_path: Path) -> None:
    reader = FakeReader()
    notified: list[int] = []
    catalog = _catalog(Database(tmp_path / "db.sqlite3"), reader, notified)
    assert asyncio.run(catalog.find("somegame")) == URL
    assert notified == [1]


def test_fresh_catalog_is_not_downloaded_again(tmp_path: Path) -> None:
    reader = FakeReader()
    catalog = _catalog(Database(tmp_path / "db.sqlite3"), reader, [])
    asyncio.run(catalog.find("somegame"))
    asyncio.run(catalog.find("somegame"))
    assert reader.reads == 1


def test_new_parser_format_forces_a_download(tmp_path: Path) -> None:
    database, reader = Database(tmp_path / "db.sqlite3"), FakeReader()
    asyncio.run(_catalog(database, reader, []).find("somegame"))
    asyncio.run(_catalog(database, reader, [], version=2).find("somegame"))
    assert reader.reads == 2
