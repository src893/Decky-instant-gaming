import sqlite3
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path

import pytest

from decky_ig.domain.errors import StorageError
from decky_ig.domain.models import CatalogEntry, NameEntry
from decky_ig.infrastructure.sqlite.catalog_store import SqliteCatalogStore
from decky_ig.infrastructure.sqlite.database import Database, _is_corruption
from decky_ig.infrastructure.sqlite.name_store import SqliteNameStore
from decky_ig.infrastructure.sqlite.quote_store import SqliteQuoteStore
from decky_ig.infrastructure.sqlite.schema import MIGRATIONS

NOW = datetime(2026, 1, 1, tzinfo=UTC)
QUOTES = (
    "CREATE TABLE IF NOT EXISTS price_quotes (app_id INTEGER PRIMARY KEY, "
    "url TEXT, price_cents INTEGER, in_stock INTEGER NOT NULL, "
    "fetched_at TEXT NOT NULL)"
)


def _query(path: Path, sql: str) -> list[tuple[object, ...]]:
    with closing(sqlite3.connect(path)) as connection:
        return connection.execute(sql).fetchall()


def test_a_new_database_is_migrated_and_uses_wal(tmp_path: Path) -> None:
    path = tmp_path / "db.sqlite3"
    with Database(path).connect():
        pass
    assert _query(path, "PRAGMA user_version") == [(len(MIGRATIONS),)]
    assert _query(path, "PRAGMA journal_mode") == [("wal",)]


def test_every_migration_records_its_own_version() -> None:
    for number, script in enumerate(MIGRATIONS, start=1):
        assert f"PRAGMA user_version = {number};" in script


def test_an_existing_unversioned_database_keeps_its_data(tmp_path: Path) -> None:
    path = tmp_path / "db.sqlite3"
    with closing(sqlite3.connect(path)) as connection:
        connection.execute(QUOTES)
        connection.execute("INSERT INTO price_quotes VALUES (1, 'u', 100, 1, 'x')")
        connection.commit()
    with Database(path).connect():
        pass
    assert _query(path, "SELECT app_id FROM price_quotes") == [(1,)]
    assert _query(path, "PRAGMA user_version") == [(len(MIGRATIONS),)]


def test_a_file_that_is_not_a_database_is_set_aside_and_rebuilt(tmp_path: Path) -> None:
    path = tmp_path / "db.sqlite3"
    path.write_bytes(b"this is definitely not sqlite" * 50)
    store = SqliteNameStore(Database(path))
    store.put(1, NameEntry("Name", NOW))
    assert store.get(1) == NameEntry("Name", NOW)
    assert path.with_suffix(".corrupt").exists()


def test_an_unopenable_path_is_an_error_not_a_corruption(tmp_path: Path) -> None:
    folder = tmp_path / "db.sqlite3"
    folder.mkdir()
    with pytest.raises(StorageError), Database(folder).connect():
        pass
    assert not folder.with_suffix(".corrupt").exists()


def test_corruption_is_told_apart_from_a_busy_database() -> None:
    busy, broken = StorageError(), StorageError()
    busy.__cause__ = sqlite3.OperationalError("database is locked")
    broken.__cause__ = sqlite3.DatabaseError("file is not a database")
    assert not _is_corruption(busy)
    assert _is_corruption(broken)


def test_bad_sql_surfaces_as_a_storage_error(tmp_path: Path) -> None:
    with pytest.raises(StorageError), Database(tmp_path / "d.db").connect() as c:
        c.execute("SELECT * FROM nowhere")


def test_an_unreadable_date_is_a_cache_miss(tmp_path: Path) -> None:
    path = tmp_path / "db.sqlite3"
    store = SqliteQuoteStore(Database(path))
    with closing(sqlite3.connect(path)) as connection:
        connection.execute(QUOTES)
        connection.execute("INSERT INTO price_quotes VALUES (9, 'u', 1, 1, 'garbage')")
        connection.commit()
    assert store.get(9, "EUR") is None


def test_name_store_round_trip_and_bad_date(tmp_path: Path) -> None:
    path = tmp_path / "db.sqlite3"
    store = SqliteNameStore(Database(path))
    assert store.get(1) is None
    store.put(1, NameEntry(None, NOW))
    assert store.get(1) == NameEntry(None, NOW)
    with closing(sqlite3.connect(path)) as connection:
        connection.execute("UPDATE app_names SET fetched_at = 'garbage'")
        connection.commit()
    assert store.get(1) is None


def test_near_names_share_a_prefix_and_ignore_wildcards(tmp_path: Path) -> None:
    store = SqliteCatalogStore(Database(tmp_path / "db.sqlite3"), 1)
    entries = [CatalogEntry(k, "u", 0) for k in ("alpha", "alphabet", "beta", "al%")]
    store.replace_all(entries, NOW)
    assert sorted(store.near("alpha")) == ["alpha", "alphabet"]
    assert store.near("al%") == ["al%"]
