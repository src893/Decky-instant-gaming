from collections.abc import Callable
from datetime import datetime, timedelta

from decky_ig.application.policies import MISS_TTL
from decky_ig.application.read_through import ReadThroughCache
from decky_ig.domain.clock import utc_now
from decky_ig.domain.models import NameEntry
from decky_ig.domain.ports import NameResolver, NameStore

HIT_TTL = timedelta(days=30)


class CachingNameResolver(ReadThroughCache[int, str | None, NameEntry]):
    """Decorator: English names rarely change, so they are cached for a long time."""

    label = "name cache"

    def __init__(
        self,
        inner: NameResolver,
        store: NameStore,
        clock: Callable[[], datetime] = utc_now,
    ) -> None:
        super().__init__(clock)
        self._inner = inner
        self._store = store

    async def english_name(self, app_id: int) -> str | None:
        return await self.get(app_id)

    async def has_fresh(self, app_id: int) -> bool:
        entry = await self._recall(app_id)
        return entry is not None and self._is_fresh(entry)

    async def remember_name(self, app_id: int, name: str | None) -> None:
        await self._remember(app_id, self._wrap(app_id, name, self._clock()))

    def _read(self, key: int) -> NameEntry | None:
        return self._store.get(key)

    def _write(self, key: int, entry: NameEntry) -> None:
        self._store.put(key, entry)

    async def _load(self, key: int) -> str | None:
        return await self._inner.english_name(key)

    def _wrap(self, _key: int, value: str | None, stamp: datetime) -> NameEntry:
        return NameEntry(value, stamp)

    def _value_of(self, entry: NameEntry) -> str | None:
        return entry.name

    def _is_fresh(self, entry: NameEntry) -> bool:
        ttl = HIT_TTL if entry.name else MISS_TTL
        return self._clock() - entry.fetched_at < ttl
