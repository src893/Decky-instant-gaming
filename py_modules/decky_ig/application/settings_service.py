from collections.abc import Mapping
from dataclasses import asdict, replace
from datetime import timedelta
from typing import Any

from decky_ig.domain.ports import SettingsStore
from decky_ig.domain.settings import Settings


class SettingsService:
    def __init__(self, store: SettingsStore) -> None:
        self._store = store
        self._current = store.load()

    @property
    def current(self) -> Settings:
        return self._current

    def ttl(self) -> timedelta:
        return timedelta(hours=self._current.ttl_hours)

    def update(self, changes: Mapping[str, Any]) -> Settings:
        self._current = replace(self._current, **changes)
        self._store.save(self._current)
        return self._current

    def as_dict(self) -> dict[str, object]:
        return asdict(self._current)
