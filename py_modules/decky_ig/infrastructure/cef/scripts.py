import json
from enum import StrEnum
from functools import cache
from pathlib import Path


class Script(StrEnum):
    EXTRACT = "extract"
    TAKE_REFRESH = "take_refresh"
    RENDER = "render"
    DUMP = "dump"
    SCAN_BEGIN = "scan_begin"
    SCAN_STEP = "scan_step"
    SCAN_END = "scan_end"


@cache
def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


class ScriptLibrary:
    def __init__(self, directory: Path) -> None:
        self._directory = directory

    def build(self, script: Script, payload: object = None) -> str:
        common = _read(self._directory / "common.js")
        body = _read(self._directory / f"{script}.js")
        argument = json.dumps(payload)
        return f"((payload) => {{\n{common}\n{body}\n}})({argument})"
