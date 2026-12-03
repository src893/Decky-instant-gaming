import logging
import sqlite3
import threading
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from pathlib import Path

from decky_ig.domain.errors import StorageError
from decky_ig.infrastructure.sqlite.schema import MIGRATIONS

LOG = logging.getLogger(__name__)
BUSY_TIMEOUT = 5.0
JOURNAL = "PRAGMA journal_mode = WAL"
SYNCHRONOUS = "PRAGMA synchronous = NORMAL"
VERSION = "PRAGMA user_version"


def _connect(path: Path) -> sqlite3.Connection:
    try:
        return sqlite3.connect(path, timeout=BUSY_TIMEOUT)
    except sqlite3.Error as error:
        raise StorageError(str(error)) from error


@contextmanager
def open_connection(path: Path) -> Iterator[sqlite3.Connection]:
    """Commit on success; any SQLite failure surfaces as a `StorageError`."""
    connection = _connect(path)
    try:
        connection.execute(SYNCHRONOUS)
        yield connection
        connection.commit()
    except sqlite3.Error as error:
        raise StorageError(str(error)) from error
    finally:
        connection.close()


def _is_corruption(error: StorageError) -> bool:
    cause = error.__cause__
    locked = isinstance(cause, sqlite3.OperationalError)
    return isinstance(cause, sqlite3.DatabaseError) and not locked


class Migrator:
    """Brings the file to the latest schema; rebuilds it when it is unreadable.

    Everything stored is a cache, so a file that is not a database is set aside
    (`.corrupt`) instead of keeping the plugin down.
    """

    def __init__(self, path: Path, migrations: Sequence[str]) -> None:
        self._path = path
        self._migrations = migrations

    def run(self) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        try:
            self._apply()
        except StorageError as error:
            if not _is_corruption(error):
                raise
            self._quarantine()
            self._apply()

    def _apply(self) -> None:
        with open_connection(self._path) as connection:
            connection.execute(JOURNAL)
            done = connection.execute(VERSION).fetchone()[0]
            for script in self._migrations[done:]:
                connection.executescript(script)

    def _quarantine(self) -> None:
        LOG.warning("database unreadable, rebuilding it: %s", self._path)
        for stale in self._path.parent.glob(f"{self._path.name}-*"):
            stale.unlink(missing_ok=True)
        self._path.replace(self._path.with_suffix(".corrupt"))


class Database:
    """SQLite file, created and migrated lazily on first use (thread-safe)."""

    def __init__(self, path: Path, migrations: Sequence[str] = MIGRATIONS) -> None:
        self._path = path
        self._migrator = Migrator(path, migrations)
        self._ready = False
        self._lock = threading.Lock()

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        self._ensure_ready()
        with open_connection(self._path) as connection:
            yield connection

    def _ensure_ready(self) -> None:
        with self._lock:
            if not self._ready:
                self._migrator.run()
                self._ready = True
