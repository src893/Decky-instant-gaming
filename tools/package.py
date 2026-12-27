"""Build the Decky archive: `python -m tools.package [output-dir] [--locales DIR]`."""

import argparse
import json
import sys
import zipfile
from pathlib import Path

from tools.translation.targets import SOURCE_NAME, TARGETS

ROOT = Path(__file__).resolve().parent.parent
PLUGIN_DIR = "Decky-instant-gaming"
ARCHIVE_NAME = f"{PLUGIN_DIR}.zip"
INCLUDED = (
    "main.py",
    "plugin.json",
    "package.json",
    "LICENSE",
    "README.md",
    "dist",
    "py_modules",
)
LOCALES_PATH = "py_modules/decky_ig/assets/locales"
REQUIRED_LOCALES = frozenset({SOURCE_NAME, *(target.steam for target in TARGETS)})
IGNORED_DIRS = frozenset({"__pycache__"})
IGNORED_SUFFIXES = frozenset({".pyc", ".pyo"})
FIXED_TIME = (2020, 1, 1, 0, 0, 0)
FILE_MODE = 0o644 << 16


class PluginArchive:
    """The files of the plugin; generated locales may come from another folder."""

    def __init__(self, root: Path, locales: Path | None = None) -> None:
        self._root = root
        self._locales = locales

    def missing(self) -> list[str]:
        return [name for name in INCLUDED if not (self._root / name).exists()]

    def missing_locales(self) -> list[str]:
        have = {
            Path(name).stem for name in self.entries() if name.startswith(LOCALES_PATH)
        }
        return sorted(REQUIRED_LOCALES - have)

    def entries(self) -> dict[str, Path]:
        """Archive name (inside the plugin folder) -> file on disk."""
        found = (path for name in INCLUDED for path in _walk(self._root / name))
        entries = {self._name(path): path for path in found if _wanted(path)}
        for path in sorted(self._locales.glob("*.json") if self._locales else []):
            entries.setdefault(f"{LOCALES_PATH}/{path.name}", path)
        return dict(sorted(entries.items()))

    def version(self) -> str:
        manifest = json.loads((self._root / "package.json").read_text("utf-8"))
        return str(manifest["version"])

    def write(self, target: Path) -> Path:
        target.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
            for name, path in self.entries().items():
                archive.writestr(_entry(name), path.read_bytes())
        return target

    def _name(self, path: Path) -> str:
        return path.relative_to(self._root).as_posix()


def _walk(path: Path) -> list[Path]:
    return sorted(path.rglob("*")) if path.is_dir() else [path]


def _wanted(path: Path) -> bool:
    parts = set(path.parts)
    return (
        path.is_file()
        and not parts & IGNORED_DIRS
        and path.suffix not in IGNORED_SUFFIXES
    )


def _entry(name: str) -> zipfile.ZipInfo:
    info = zipfile.ZipInfo(f"{PLUGIN_DIR}/{name}", FIXED_TIME)
    info.external_attr = FILE_MODE
    info.compress_type = zipfile.ZIP_DEFLATED
    return info


def _arguments(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", nargs="?", default="build", type=Path)
    parser.add_argument("--locales", type=Path, help="folder of generated locales")
    return parser.parse_args(argv)


def _problems(archive: PluginArchive) -> list[str]:
    problems = []
    if archive.missing():
        problems.append(
            f"missing: {', '.join(archive.missing())} (run `npm run build`)"
        )
    if archive.missing_locales():
        names = ", ".join(archive.missing_locales())
        problems.append(
            f"missing locales: {names} (see --locales, or run tools.fetch_locales)"
        )
    return problems


def main(argv: list[str]) -> int:
    args = _arguments(argv)
    archive = PluginArchive(ROOT, args.locales)
    problems = _problems(archive)
    if problems:
        sys.stderr.write("\n".join(problems) + "\n")
        return 1
    target = args.output / ARCHIVE_NAME
    sys.stdout.write(f"{archive.write(target)} (v{archive.version()})\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
