from datetime import datetime

from decky_ig.domain.models import CacheEntry, PriceQuote
from decky_ig.infrastructure.sqlite.database import Database

SELECT = (
    "SELECT url, price_cents, in_stock, fetched_at FROM price_quotes WHERE app_id = ?"
)
DELETE = "DELETE FROM price_quotes WHERE app_id = ?"
READ_FORMAT = "SELECT version FROM quote_format WHERE id = 1"
STAMP_FORMAT = "INSERT OR REPLACE INTO quote_format VALUES (1, ?)"
UPSERT = "INSERT OR REPLACE INTO price_quotes VALUES (?, ?, ?, ?, ?)"


def _to_entry(row: tuple[str | None, int | None, int, str]) -> CacheEntry:
    url, cents, in_stock, fetched_at = row
    quote = None
    if url is not None and cents is not None:
        quote = PriceQuote(url, cents, bool(in_stock))
    return CacheEntry(quote, datetime.fromisoformat(fetched_at))


class SqliteQuoteStore:
    def __init__(self, database: Database, version: int = 1) -> None:
        self._database = database
        self._drop_quotes_of_other_formats(version)

    def _drop_quotes_of_other_formats(self, version: int) -> None:
        with self._database.connect() as connection:
            row = connection.execute(READ_FORMAT).fetchone()
            if row is None or row[0] != version:
                connection.execute("DELETE FROM price_quotes")
                connection.execute(STAMP_FORMAT, (version,))

    def get(self, app_id: int) -> CacheEntry | None:
        with self._database.connect() as connection:
            row = connection.execute(SELECT, (app_id,)).fetchone()
        return None if row is None else _to_entry(row)

    def put(self, app_id: int, entry: CacheEntry) -> None:
        quote = entry.quote
        values = (
            app_id,
            quote.url if quote else None,
            quote.price_cents if quote else None,
            quote.in_stock if quote else True,
            entry.fetched_at.isoformat(),
        )
        with self._database.connect() as connection:
            connection.execute(UPSERT, values)

    def delete(self, app_id: int) -> None:
        with self._database.connect() as connection:
            connection.execute(DELETE, (app_id,))

    def clear(self) -> None:
        with self._database.connect() as connection:
            connection.execute("DELETE FROM price_quotes")
