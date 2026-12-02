import json
from dataclasses import asdict, fields
from pathlib import Path
from typing import Any

from decky_ig.domain.settings import Settings


class JsonSettingsStore:
    def __init__(self, path: Path) -> None:
        self._path = path

    def load(self) -> Settings:
        try:
            raw = json.loads(self._path.read_text(encoding="utf-8"))
            return Settings(**self._known(raw))
        except (OSError, ValueError, TypeError):
            return Settings()

    @staticmethod
    def _known(raw: dict[str, Any]) -> dict[str, Any]:
        names = {field.name for field in fields(Settings)}
        return {key: value for key, value in raw.items() if key in names}

    def save(self, settings: Settings) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        staging = self._path.with_suffix(".tmp")
        staging.write_text(json.dumps(asdict(settings)), encoding="utf-8")
        staging.replace(self._path)
