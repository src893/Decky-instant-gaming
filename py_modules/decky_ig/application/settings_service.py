from collections.abc import Mapping
from dataclasses import fields, replace
from datetime import timedelta
from typing import Any, TypedDict

from decky_ig.domain.ports import SettingsStore
from decky_ig.domain.settings import Settings


class SettingsPayload(TypedDict):
    enabled: bool
    ttl_hours: int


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
        unknown = set(changes) - {field.name for field in fields(Settings)}
        if unknown:
            message = f"unknown setting: {', '.join(sorted(unknown))}"
            raise ValueError(message)
        self._current = replace(self._current, **changes)
        self._store.save(self._current)
        return self._current

    def as_payload(self) -> SettingsPayload:
        current = self._current
        return {"enabled": current.enabled, "ttl_hours": int(current.ttl_hours)}
