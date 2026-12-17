"""Layering and I/O rules live in `[tool.importlinter]` (run `lint-imports`).

What import-linter cannot express stays here.
"""

import ast
from pathlib import Path

DOMAIN = Path(__file__).resolve().parents[1] / "py_modules" / "decky_ig" / "domain"
STDLIB_ONLY = {"decky_ig", "dataclasses", "datetime", "enum", "typing", "re"}
STDLIB_ONLY |= {"collections", "itertools", "unicodedata", "functools", "decimal"}


def _imported_roots(path: Path) -> set[str]:
    roots: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.ImportFrom):
            roots.add((node.module or "").split(".")[0])
        elif isinstance(node, ast.Import):
            roots.update(alias.name.split(".")[0] for alias in node.names)
    return roots


def test_domain_has_no_third_party_dependency() -> None:
    for path in DOMAIN.rglob("*.py"):
        assert _imported_roots(path) <= STDLIB_ONLY, path
