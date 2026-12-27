"""Rejects commit messages that do not follow `type/scope: Subject`."""

import re
import subprocess
import sys
from pathlib import Path

TYPES = "feature|fix|docs|style|refactor|perf|test|build|ci|chore|revert"
FORMAT = re.compile(rf"^(?:{TYPES})/[a-z0-9]+(?:-[a-z0-9]+)*: \S.*$")
VERSION_BUMP = re.compile(r"^Bump to v?\d+\.\d+\.\d+(?:-[0-9A-Za-z.]+)?$")
MAX_LENGTH = 100
EXPECTED = "type/scope: Subject (types: " + TYPES.replace("|", ", ") + ")"


def violation(subject: str) -> str | None:
    """Why the subject line is refused, or None when it is accepted."""
    if subject.startswith("Merge ") or VERSION_BUMP.match(subject):
        return None
    if len(subject) > MAX_LENGTH:
        return f"longer than {MAX_LENGTH} characters"
    if not FORMAT.match(subject):
        return f"expected {EXPECTED}"
    return None


def subject_of(message: str) -> str:
    """First line of a commit message that is not a comment."""
    for line in message.splitlines():
        if line.strip() and not line.startswith("#"):
            return line.rstrip()
    return ""


def subjects_in(revision_range: str, cwd: Path | None = None) -> list[str]:
    """Subjects of the non-merge commits of a git revision range."""
    log = subprocess.run(  # noqa: S603
        ["git", "log", "--no-merges", "--format=%s", revision_range],  # noqa: S607
        check=True,
        capture_output=True,
        text=True,
        cwd=cwd,
    )
    return log.stdout.splitlines()


def collect(argv: list[str]) -> list[str]:
    """Subjects to check: a message file, `--range A..B` or `--subject TEXT`."""
    if argv[:1] == ["--range"]:
        return subjects_in(argv[1])
    if argv[:1] == ["--subject"]:
        return [argv[1].strip()]
    return [subject_of(Path(argv[0]).read_text(encoding="utf-8"))]


def main(argv: list[str]) -> int:
    failures = [(s, violation(s)) for s in collect(argv[1:])]
    for subject, reason in failures:
        if reason:
            sys.stderr.write(f"Commit message refused ({reason}): {subject!r}\n")
    return int(any(reason for _, reason in failures))


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
