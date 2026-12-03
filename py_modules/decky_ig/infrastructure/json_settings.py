import json
import os
from dataclasses import asdict, fields
from pathlib import Path
from typing import Any

from decky_ig.domain.settings import Settings


class JsonSettingsStore:
    """Reads the settings (falling back to a legacy file) and saves them atomically."""

    def __init__(self, path: Path, legacy: Path | None = None) -> None:
        self._path = path
        self._legacy = legacy

    def load(self) -> Settings:
        raw = self._read(self._path)
        if raw is None and self._legacy is not None:
            raw = self._read(self._legacy)
        return self._build(raw)

    @staticmethod
    def _read(path: Path) -> object:
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None

    @classmethod
    def _build(cls, raw: object) -> Settings:
        if not isinstance(raw, dict):
            return Settings()
        try:
            return Settings(**cls._known(raw))
        except (TypeError, ValueError):
            return Settings()

    @staticmethod
    def _known(raw: dict[str, Any]) -> dict[str, Any]:
        names = {field.name for field in fields(Settings)}
        return {key: value for key, value in raw.items() if key in names}

    def save(self, settings: Settings) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        staging = self._path.with_suffix(".tmp")
        with staging.open("w", encoding="utf-8") as handle:
            handle.write(json.dumps(asdict(settings)))
            handle.flush()
            os.fsync(handle.fileno())
        staging.replace(self._path)
