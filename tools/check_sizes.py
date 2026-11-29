import ast
import sys
from pathlib import Path

LIMITS = {"function": 15, "method": 35, "class": 50}


def _kind(node: ast.AST, parent: ast.AST) -> str | None:
    if isinstance(node, ast.ClassDef):
        return "class"
    if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
        return "method" if isinstance(parent, ast.ClassDef) else "function"
    return None


def _violations(path: Path) -> list[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    found: list[str] = []
    for parent in ast.walk(tree):
        for node in ast.iter_child_nodes(parent):
            kind = _kind(node, parent)
            span = getattr(node, "end_lineno", 0) - getattr(node, "lineno", 0) + 1
            if kind and span > LIMITS[kind]:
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
