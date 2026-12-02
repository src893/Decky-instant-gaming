import ast
import sys
from collections.abc import Iterator
from pathlib import Path

LIMITS = {"function": 15, "method": 35, "class": 50}


Definition = ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef


def _kind(node: Definition, parent: ast.AST) -> str:
    if isinstance(node, ast.ClassDef):
        return "class"
    return "method" if isinstance(parent, ast.ClassDef) else "function"


def _definitions(tree: ast.AST) -> Iterator[tuple[Definition, ast.AST]]:
    for parent in ast.walk(tree):
        for node in ast.iter_child_nodes(parent):
            if isinstance(node, Definition):
                yield node, parent


def _violations(path: Path) -> list[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    found: list[str] = []
    for node, parent in _definitions(tree):
        kind = _kind(node, parent)
        span = (node.end_lineno or node.lineno) - node.lineno + 1
        if span > LIMITS[kind]:
            found.append(
                f"{path}:{node.lineno} {kind} {node.name} "
                f"spans {span} lines (max {LIMITS[kind]})"
            )
    return found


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
