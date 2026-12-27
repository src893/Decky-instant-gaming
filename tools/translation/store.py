"""Flat view of a locale file and the incremental plan."""

import json
from collections.abc import Mapping
from pathlib import Path

Flat = dict[str, str]
INDENT = 2


def flatten(document: Mapping[str, Mapping[str, str]]) -> Flat:
    return {
        f"{section}.{key}": text
        for section, texts in document.items()
        for key, text in texts.items()
    }


def nest(flat: Mapping[str, str], order: list[str]) -> dict[str, dict[str, str]]:
    """Rebuild the sectioned document, keys in the order of the source."""
    document: dict[str, dict[str, str]] = {}
    for name in order:
        if name in flat:
            section, key = name.split(".", 1)
            document.setdefault(section, {})[key] = flat[name]
    return document


def read(path: Path) -> Flat:
    if not path.exists():
        return {}
    return flatten(json.loads(path.read_text(encoding="utf-8")))


def write(path: Path, document: Mapping[str, Mapping[str, str]]) -> None:
    text = json.dumps(document, ensure_ascii=False, indent=INDENT)
    path.write_text(f"{text}\n", encoding="utf-8")


def stale(source: Flat, snapshot: Flat, current: Flat) -> list[str]:
    """Keys to (re)translate: never translated, or whose English text changed."""
    return [
        name
        for name, text in source.items()
        if name not in current or snapshot.get(name) != text
    ]
