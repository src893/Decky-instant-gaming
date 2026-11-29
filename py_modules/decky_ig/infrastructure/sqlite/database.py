import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

QUOTES_TABLE = """
CREATE TABLE IF NOT EXISTS price_quotes (
    app_id INTEGER PRIMARY KEY,
    url TEXT,
    price_cents INTEGER,
    in_stock INTEGER NOT NULL,
    fetched_at TEXT NOT NULL
)
"""
DROP_LEGACY_QUOTES = "DROP TABLE IF EXISTS quotes"
CATALOG_TABLE = """
CREATE TABLE IF NOT EXISTS catalog (
    name_key TEXT NOT NULL,
    url TEXT NOT NULL,
    rank INTEGER NOT NULL
)
"""
CATALOG_INDEX = "CREATE INDEX IF NOT EXISTS catalog_name ON catalog (name_key, rank)"
CATALOG_META = """
CREATE TABLE IF NOT EXISTS catalog_meta (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    refreshed_at TEXT NOT NULL
)
"""
CATALOG_FORMAT = """
CREATE TABLE IF NOT EXISTS catalog_format (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    version INTEGER NOT NULL
)
"""
QUOTE_FORMAT = """
CREATE TABLE IF NOT EXISTS quote_format (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    version INTEGER NOT NULL
)
"""
SCHEMA = (
    DROP_LEGACY_QUOTES,
    QUOTES_TABLE,
    CATALOG_TABLE,
    CATALOG_INDEX,
    CATALOG_META,
    CATALOG_FORMAT,
    QUOTE_FORMAT,
)


class Database:
    def __init__(self, path: Path) -> None:
        self._path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as connection:
            for statement in SCHEMA:
                connection.execute(statement)

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self._path)
        try:
            yield connection
            connection.commit()
        finally:
            connection.close()
