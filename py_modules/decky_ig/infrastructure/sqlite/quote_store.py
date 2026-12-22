from datetime import datetime

from decky_ig.domain.models import CacheEntry, PriceQuote
from decky_ig.domain.money import Money
from decky_ig.infrastructure.sqlite.database import Database

SELECT = (
    "SELECT url, price_cents, currency, in_stock, fetched_at "
    "FROM price_quotes WHERE app_id = ? AND market = ?"
)
DELETE = "DELETE FROM price_quotes WHERE app_id = ?"
READ_FORMAT = "SELECT version FROM quote_format WHERE id = 1"
STAMP_FORMAT = "INSERT OR REPLACE INTO quote_format (id, version) VALUES (1, ?)"
READ_RELEASE = "SELECT release FROM miss_release WHERE id = 1"
STAMP_RELEASE = "INSERT OR REPLACE INTO miss_release (id, release) VALUES (1, ?)"
UPSERT = (
    "INSERT OR REPLACE INTO price_quotes "
    "(app_id, market, url, price_cents, currency, in_stock, fetched_at) "
    "VALUES (?, ?, ?, ?, ?, ?, ?)"
)


def _to_entry(
    row: tuple[str | None, int | None, str, int, str], market: str
) -> CacheEntry | None:
    url, cents, currency, in_stock, fetched_at = row
    try:
        stamp = datetime.fromisoformat(fetched_at)
    except ValueError:
        return None
    quote = None
    if url is not None and cents is not None:
        quote = PriceQuote(url, Money(cents, currency), bool(in_stock))
    return CacheEntry(quote, stamp, market)


class SqliteQuoteStore:
    def __init__(self, database: Database, version: int = 1) -> None:
        self._database = database
        self._version = version

    def prepare(self) -> None:
        """Drop the quotes written with another data format."""
        with self._database.connect() as connection:
            row = connection.execute(READ_FORMAT).fetchone()
            if row is None or row[0] != self._version:
                connection.execute("DELETE FROM price_quotes")
                connection.execute(STAMP_FORMAT, (self._version,))

    def forget_misses(self, release: str) -> None:
        """Drop the "no offer" entries written by another plugin release.

        A new release may match titles the previous one could not.
        """
        with self._database.connect() as connection:
            row = connection.execute(READ_RELEASE).fetchone()
            if row is None or row[0] != release:
                connection.execute("DELETE FROM price_quotes WHERE url IS NULL")
                connection.execute(STAMP_RELEASE, (release,))

    def get(self, app_id: int, market: str) -> CacheEntry | None:
        with self._database.connect() as connection:
            row = connection.execute(SELECT, (app_id, market)).fetchone()
        return None if row is None else _to_entry(row, market)

    def put(self, app_id: int, entry: CacheEntry) -> None:
        quote = entry.quote
        values = (
            app_id,
            entry.market,
            quote.url if quote else None,
            quote.price.cents if quote else None,
            quote.price.currency if quote else entry.market,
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
