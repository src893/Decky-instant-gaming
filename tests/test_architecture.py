import ast
from pathlib import Path

import pytest

ROOT = Path("py_modules/decky_ig")
FORBIDDEN = {
    "domain": ("application", "infrastructure", "composition", "entrypoint"),
    "application": ("infrastructure", "composition", "entrypoint"),
    "infrastructure": ("application", "composition", "entrypoint"),
}


def _imports(path: Path) -> set[str]:
    found: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.ImportFrom) and node.module:
            found.add(node.module)
        elif isinstance(node, ast.Import):
            found.update(alias.name for alias in node.names)
    return found


@pytest.mark.parametrize("layer", sorted(FORBIDDEN))
def test_layers_only_depend_downwards(layer: str) -> None:
    for path in (ROOT / layer).rglob("*.py"):
        for module in _imports(path):
            for banned in FORBIDDEN[layer]:
                assert not module.startswith(f"decky_ig.{banned}"), (path, module)


STDLIB_ONLY = {"decky_ig", "dataclasses", "datetime", "enum", "typing", "re"}
STDLIB_ONLY |= {"collections", "itertools", "unicodedata", "functools"}


def test_domain_has_no_third_party_dependency() -> None:
    modules = {m for p in (ROOT / "domain").rglob("*.py") for m in _imports(p)}
    assert {m.split(".")[0] for m in modules} <= STDLIB_ONLY
