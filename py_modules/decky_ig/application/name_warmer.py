import logging
from collections.abc import Sequence
from typing import Protocol

from decky_ig.domain.errors import ProviderUnavailableError
from decky_ig.domain.ports import BatchNameSource

LOG = logging.getLogger(__name__)


class NameCache(Protocol):
    async def has_fresh(self, app_id: int) -> bool: ...

    async def remember_name(self, app_id: int, name: str | None) -> None: ...


class NameWarmer:
    """Fills the name cache for many apps in one request instead of one each.

    Each app is tried once per session; a failing batch is not an error, the
    per-app lookups still work as the fallback.
    """

    def __init__(self, cache: NameCache, source: BatchNameSource) -> None:
        self._cache = cache
        self._source = source
        self._tried: set[int] = set()

    async def prefetch(self, app_ids: Sequence[int]) -> None:
        fresh = [i for i in dict.fromkeys(app_ids) if i not in self._tried]
        self._tried.update(fresh)
        missing = [i for i in fresh if not await self._cache.has_fresh(i)]
        if missing:
            await self._load(missing)

    async def _load(self, app_ids: list[int]) -> None:
        try:
            names = await self._source.english_names(app_ids)
        except ProviderUnavailableError:
            LOG.warning("names: batch failed, falling back to single requests")
            return
        for app_id, name in names.items():
            await self._cache.remember_name(app_id, name)
        LOG.info("names: batch ok (%d asked, %d answered)", len(app_ids), len(names))
