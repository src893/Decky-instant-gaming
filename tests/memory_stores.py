"""In-memory reference implementations of the storage ports.

They define the behaviour every adapter must match (see test_port_contracts).
"""

from datetime import datetime

from decky_ig.domain.models import CacheEntry, CatalogEntry, NameEntry
from decky_ig.domain.money import DEFAULT_CURRENCY
from decky_ig.domain.settings import Settings

NEAR_PREFIX = 12


class MemoryQuotes:
    def __init__(self) -> None:
        self._rows: dict[tuple[int, str], CacheEntry] = {}

    def get(self, app_id: int, market: str = DEFAULT_CURRENCY) -> CacheEntry | None:
        return self._rows.get((app_id, market))

    def put(self, app_id: int, entry: CacheEntry) -> None:
        self._rows[(app_id, entry.market)] = entry

    def delete(self, app_id: int) -> None:
        for key in [key for key in self._rows if key[0] == app_id]:
            del self._rows[key]

    def clear(self) -> None:
        self._rows.clear()


class MemoryNames:
    def __init__(self) -> None:
        self._rows: dict[int, NameEntry] = {}

    def get(self, app_id: int) -> NameEntry | None:
        return self._rows.get(app_id)

    def put(self, app_id: int, entry: NameEntry) -> None:
        self._rows[app_id] = entry


class MemoryCatalog:
    def __init__(self) -> None:
        self._entries: list[CatalogEntry] = []
        self._stamp: datetime | None = None

    def find(self, name_key: str) -> str | None:
        matches = [e for e in self._entries if e.name_key == name_key]
        return min(matches, key=lambda e: e.rank).url if matches else None

    def near(self, name_key: str) -> list[str]:
        prefix = name_key[:NEAR_PREFIX]
        keys = {e.name_key for e in self._entries if e.name_key.startswith(prefix)}
        return sorted(keys)

    def refreshed_at(self) -> datetime | None:
        return self._stamp

    def replace_all(self, entries: list[CatalogEntry], refreshed_at: datetime) -> None:
        self._entries = list(entries)
        self._stamp = refreshed_at


class MemorySettings:
    def __init__(self) -> None:
        self._settings = Settings()

    def load(self) -> Settings:
        return self._settings

    def save(self, settings: Settings) -> None:
        self._settings = settings
