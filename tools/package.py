"""Build the Decky install archive: `python tools/package.py [output-dir]`."""

import json
import sys
import zipfile
from pathlib import Path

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
IGNORED_DIRS = frozenset({"__pycache__"})
IGNORED_SUFFIXES = frozenset({".pyc", ".pyo"})
FIXED_TIME = (2020, 1, 1, 0, 0, 0)
FILE_MODE = 0o644 << 16


class PluginArchive:
    def __init__(self, root: Path) -> None:
        self._root = root

    def missing(self) -> list[str]:
        return [name for name in INCLUDED if not (self._root / name).exists()]

    def files(self) -> list[Path]:
        found = (path for name in INCLUDED for path in self._walk(self._root / name))
        return sorted(path for path in found if self._wanted(path))

    def version(self) -> str:
        manifest = json.loads((self._root / "package.json").read_text("utf-8"))
        return str(manifest["version"])

    def write(self, target: Path) -> Path:
        target.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
            for path in self.files():
                archive.writestr(self._entry(path), path.read_bytes())
        return target

    @staticmethod
    def _walk(path: Path) -> list[Path]:
        return sorted(path.rglob("*")) if path.is_dir() else [path]

    @staticmethod
    def _wanted(path: Path) -> bool:
        parts = set(path.parts)
        return (
            path.is_file()
            and not parts & IGNORED_DIRS
            and path.suffix not in IGNORED_SUFFIXES
        )

    def _entry(self, path: Path) -> zipfile.ZipInfo:
        name = f"{PLUGIN_DIR}/{path.relative_to(self._root).as_posix()}"
        info = zipfile.ZipInfo(name, FIXED_TIME)
        info.external_attr = FILE_MODE
        info.compress_type = zipfile.ZIP_DEFLATED
        return info


def main(argv: list[str]) -> int:
    archive = PluginArchive(ROOT)
    missing = archive.missing()
    if missing:
        sys.stderr.write(f"missing: {', '.join(missing)} (run `npm run build`)\n")
        return 1
    target = Path(argv[0] if argv else "build") / ARCHIVE_NAME
    sys.stdout.write(f"{archive.write(target)} (v{archive.version()})\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
