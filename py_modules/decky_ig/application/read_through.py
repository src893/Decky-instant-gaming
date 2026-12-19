import asyncio
import logging
from abc import ABC, abstractmethod
from collections.abc import Callable
from datetime import datetime
from typing import Generic, TypeVar

from decky_ig.domain.clock import utc_now
from decky_ig.domain.errors import StorageError

LOG = logging.getLogger(__name__)
K = TypeVar("K")
V = TypeVar("V")
E = TypeVar("E")


class ReadThroughCache(ABC, Generic[K, V, E]):
    """Template Method: serve a fresh stored entry, else load, store and return.

    A failing store only costs a reload, it never fails the lookup.
    """

    label = "cache"

    def __init__(self, clock: Callable[[], datetime] = utc_now) -> None:
        self._clock = clock

    async def get(self, key: K) -> V:
        entry = await self._recall(key)
        if entry is not None and self._is_fresh(entry):
            return self._value_of(entry)
        value = await self._load(key)
        await self._remember(key, self._wrap(key, value, self._clock()))
        return value

    async def _recall(self, key: K) -> E | None:
        try:
            return await asyncio.to_thread(self._read, key)
        except StorageError:
            LOG.warning("%s unreadable", self.label, exc_info=True)
            return None

    async def _remember(self, key: K, entry: E) -> None:
        try:
            await asyncio.to_thread(self._write, key, entry)
        except StorageError:
            LOG.warning("%s not writable", self.label, exc_info=True)

    @abstractmethod
    def _read(self, key: K) -> E | None: ...

    @abstractmethod
    def _write(self, key: K, entry: E) -> None: ...

    @abstractmethod
    async def _load(self, key: K) -> V: ...

    @abstractmethod
    def _wrap(self, key: K, value: V, stamp: datetime) -> E: ...

    @abstractmethod
    def _value_of(self, entry: E) -> V: ...

    @abstractmethod
    def _is_fresh(self, entry: E) -> bool: ...
