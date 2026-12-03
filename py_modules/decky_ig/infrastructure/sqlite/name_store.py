from datetime import datetime

from decky_ig.domain.models import NameEntry
from decky_ig.infrastructure.sqlite.database import Database

SELECT = "SELECT name, fetched_at FROM app_names WHERE app_id = ?"
UPSERT = "INSERT OR REPLACE INTO app_names (app_id, name, fetched_at) VALUES (?, ?, ?)"


class SqliteNameStore:
    def __init__(self, database: Database) -> None:
        self._database = database

    def get(self, app_id: int) -> NameEntry | None:
        with self._database.connect() as connection:
            row = connection.execute(SELECT, (app_id,)).fetchone()
        if row is None:
            return None
        try:
            return NameEntry(row[0], datetime.fromisoformat(row[1]))
        except ValueError:
            return None

    def put(self, app_id: int, entry: NameEntry) -> None:
        values = (app_id, entry.name, entry.fetched_at.isoformat())
        with self._database.connect() as connection:
            connection.execute(UPSERT, values)
