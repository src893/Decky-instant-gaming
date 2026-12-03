"""Prints the release notes of one version from CHANGELOG.md."""

import re
import sys
from pathlib import Path

HEADING = re.compile(r"^## \[(?P<version>[^\]]+)\][^\n]*$", re.MULTILINE)
LINK_DEFINITION = re.compile(r"^\[[^\]]+\]: \S+$", re.MULTILINE)


def section(text: str, version: str) -> str | None:
    """Body of the `## [version]` section, or None when it is missing or empty."""
    headings = list(HEADING.finditer(text))
    for index, heading in enumerate(headings):
        if heading.group("version") != version:
            continue
        end = headings[index + 1].start() if index + 1 < len(headings) else len(text)
        body = LINK_DEFINITION.sub("", text[heading.end() : end]).strip()
        return body or None
    return None


def main(argv: list[str]) -> int:
    notes = section(Path("CHANGELOG.md").read_text(encoding="utf-8"), argv[1])
    if notes is None:
        sys.stderr.write(f"CHANGELOG.md has no notes for {argv[1]}\n")
        return 1
    sys.stdout.write(notes + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
