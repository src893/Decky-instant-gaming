import ast
import sys
from collections.abc import Iterator
from pathlib import Path

ALLOWED: frozenset[float] = frozenset({-1, 0, 1})


def _is_constant_target(node: ast.AST) -> bool:
    targets = (
        node.targets
        if isinstance(node, ast.Assign)
        else [getattr(node, "target", None)]
    )
    return any(isinstance(t, ast.Name) and t.id.isupper() for t in targets)


def _named_ids(tree: ast.Module) -> set[int]:
    scopes: list[ast.stmt] = list(tree.body)
    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            scopes.extend(node.body)
    ids: set[int] = set()
    for node in scopes:
        if isinstance(node, ast.Assign | ast.AnnAssign) and _is_constant_target(node):
            ids.update(id(child) for child in ast.walk(node))
    return ids


def _literals(tree: ast.Module) -> Iterator[ast.Constant]:
    for node in ast.walk(tree):
        if not isinstance(node, ast.Constant) or isinstance(node.value, bool):
            continue
        value = node.value
        if isinstance(value, int | float) and value not in ALLOWED:
            yield node


def _violations(path: Path) -> list[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    named = _named_ids(tree)
    return [
        f"{path}:{node.lineno} magic number {node.value!r}"
        for node in _literals(tree)
        if id(node) not in named
    ]


def _python_files(root: str) -> list[Path]:
    path = Path(root)
    return [path] if path.is_file() else sorted(path.rglob("*.py"))


def main(roots: list[str]) -> int:
    files = [file for root in roots for file in _python_files(root)]
    problems = [line for file in files for line in _violations(file)]
    sys.stdout.write("\n".join(problems) + ("\n" if problems else ""))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:] or ["."]))
