import ast
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1] / "py_modules" / "decky_ig"
FORBIDDEN = {
    "domain": ("application", "infrastructure", "composition", "entrypoint"),
    "application": ("infrastructure", "composition", "entrypoint"),
    "infrastructure": ("application", "composition", "entrypoint"),
}
IO_LIBRARIES = {"aiohttp", "sqlite3", "certifi", "ssl", "socket", "zlib"}


def _imports(path: Path) -> set[str]:
    found: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.ImportFrom):
            assert node.level == 0, f"{path}: use absolute imports"
            found.add(node.module or "")
        elif isinstance(node, ast.Import):
            found.update(alias.name for alias in node.names)
    return found


def _layer_imports(layer: str) -> dict[Path, set[str]]:
    return {path: _imports(path) for path in (ROOT / layer).rglob("*.py")}


@pytest.mark.parametrize("layer", sorted(FORBIDDEN))
def test_layers_only_depend_downwards(layer: str) -> None:
    for path, modules in _layer_imports(layer).items():
        for module in modules:
            for banned in FORBIDDEN[layer]:
                assert not module.startswith(f"decky_ig.{banned}"), (path, module)


@pytest.mark.parametrize("layer", ["domain", "application"])
def test_inner_layers_do_no_io_themselves(layer: str) -> None:
    for path, modules in _layer_imports(layer).items():
        used = {module.split(".")[0] for module in modules}
        assert not used & IO_LIBRARIES, (path, used & IO_LIBRARIES)


STDLIB_ONLY = {"decky_ig", "dataclasses", "datetime", "enum", "typing", "re"}
STDLIB_ONLY |= {"collections", "itertools", "unicodedata", "functools"}


def test_domain_has_no_third_party_dependency() -> None:
    modules = {m for ms in _layer_imports("domain").values() for m in ms}
    assert {m.split(".")[0] for m in modules} <= STDLIB_ONLY
