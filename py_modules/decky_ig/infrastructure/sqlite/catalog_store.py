from datetime import datetime

from decky_ig.domain.models import CatalogEntry
from decky_ig.infrastructure.sqlite.database import Database

FIND = "SELECT url FROM catalog WHERE name_key = ? ORDER BY rank LIMIT 1"
NEAR = (
    "SELECT DISTINCT name_key FROM catalog "
    "WHERE name_key >= ? AND name_key < ? LIMIT 200"
)
NEAR_PREFIX = 12
PREFIX_END = "\uffff"
REFRESHED = "SELECT refreshed_at FROM catalog_meta WHERE id = 1"
FORMAT = "SELECT version FROM catalog_format WHERE id = 1"
INSERT = "INSERT INTO catalog (name_key, url, rank) VALUES (?, ?, ?)"
STAMP = "INSERT OR REPLACE INTO catalog_meta (id, refreshed_at) VALUES (1, ?)"
STAMP_FORMAT = "INSERT OR REPLACE INTO catalog_format (id, version) VALUES (1, ?)"


class SqliteCatalogStore:
    def __init__(self, database: Database, version: int) -> None:
        self._database = database
        self._version = version

    def find(self, name_key: str) -> str | None:
        with self._database.connect() as connection:
            row = connection.execute(FIND, (name_key,)).fetchone()
        return None if row is None else row[0]

    def near(self, name_key: str) -> list[str]:
        prefix = name_key[:NEAR_PREFIX]
        with self._database.connect() as connection:
            rows = connection.execute(NEAR, (prefix, prefix + PREFIX_END))
            return [row[0] for row in rows]

    def refreshed_at(self) -> datetime | None:
        with self._database.connect() as connection:
            stamp = connection.execute(REFRESHED).fetchone()
            stored = connection.execute(FORMAT).fetchone()
        if stamp is None or stored is None or stored[0] != self._version:
            return None
        return datetime.fromisoformat(stamp[0])

    def replace_all(self, entries: list[CatalogEntry], refreshed_at: datetime) -> None:
        rows = [(e.name_key, e.url, e.rank) for e in entries]
        with self._database.connect() as connection:
            connection.execute("DELETE FROM catalog")
            connection.executemany(INSERT, rows)
            connection.execute(STAMP, (refreshed_at.isoformat(),))
            connection.execute(STAMP_FORMAT, (self._version,))
