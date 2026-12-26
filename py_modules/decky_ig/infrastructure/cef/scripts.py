import json
from enum import StrEnum
from functools import cache
from pathlib import Path


class Script(StrEnum):
    EXTRACT = "extract"
    TAKE_REFRESH = "take_refresh"
    RENDER = "render"
    DUMP = "dump"
    MARKET = "market"
    WISHLIST = "wishlist"
    ACCOUNT = "account"
    SCAN_BEGIN = "scan_begin"
    SCAN_STEP = "scan_step"
    SCAN_END = "scan_end"


@cache
def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


SHARED = ("locales", "common")


class ScriptLibrary:
    def __init__(self, directory: Path) -> None:
        self._directory = directory

    def build(self, script: Script, payload: object = None) -> str:
        parts = [_read(self._directory / f"{name}.js") for name in (*SHARED, script)]
        argument, body = json.dumps(payload), "\n".join(parts)
        return f"((payload) => {{\n{body}\n}})({argument})"
