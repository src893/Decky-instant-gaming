"""Fetch the generated locales from the `i18n` branch into the working tree.

`python -m tools.fetch_locales` writes them next to english.json (git ignores them), so
the plugin can run with every language and `python -m tools.package` finds them.
"""

import subprocess
import sys
from pathlib import Path

from tools.translation.targets import SOURCE_NAME

ROOT = Path(__file__).resolve().parent.parent
LOCALES = ROOT / "py_modules" / "decky_ig" / "assets" / "locales"
REMOTE = "origin"
BRANCH = "i18n"


def _git(root: Path, *arguments: str) -> bytes:
    done = subprocess.run(  # noqa: S603
        ["git", "-C", str(root), *arguments],  # noqa: S607
        check=True,
        capture_output=True,
    )
    return done.stdout


def fetch(root: Path, out: Path, remote: str = REMOTE) -> list[str]:
    """Write the generated locales of the remote branch into `out`."""
    ref = f"refs/remotes/{remote}/{BRANCH}"
    _git(root, "fetch", "--no-tags", remote, f"{BRANCH}:{ref}")
    names = _git(root, "ls-tree", "-r", "--name-only", ref).decode().split()
    wanted = [n for n in names if n.endswith(".json") and n != f"{SOURCE_NAME}.json"]
    out.mkdir(parents=True, exist_ok=True)
    for name in wanted:
        (out / name).write_bytes(_git(root, "show", f"{ref}:{name}"))
    return wanted


def main() -> int:
    try:
        names = fetch(ROOT, LOCALES)
    except subprocess.CalledProcessError as error:
        detail = error.stderr.decode(errors="replace").strip()
        sys.stderr.write(f"cannot read the {BRANCH} branch: {detail}\n")
        return 1
    sys.stdout.write(f"{len(names)} locale(s) written to {LOCALES}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
