import importlib.util
from pathlib import Path
from types import ModuleType

import pytest

SAMPLE = """# Changelog

## [Unreleased]

## [1.2.0] - 2026-01-02

### Added
- Something.

## [1.1.0]

### Fixed
- Else.

[1.2.0]: https://example.test/1.2.0
"""


def _tool() -> ModuleType:
    path = Path(__file__).resolve().parents[1] / "tools" / "changelog.py"
    spec = importlib.util.spec_from_file_location("changelog_tool", path)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_section_returns_the_body_of_the_requested_version() -> None:
    notes = _tool().section(SAMPLE, "1.2.0")
    assert notes == "### Added\n- Something."


def test_last_section_drops_link_definitions() -> None:
    assert _tool().section(SAMPLE, "1.1.0") == "### Fixed\n- Else."


@pytest.mark.parametrize("version", ["Unreleased", "9.9.9"])
def test_empty_or_unknown_sections_give_none(version: str) -> None:
    assert _tool().section(SAMPLE, version) is None


def test_main_prints_the_notes_or_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "CHANGELOG.md").write_text(SAMPLE, encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    assert _tool().main(["x", "1.2.0"]) == 0
    assert "Something" in capsys.readouterr().out
    assert _tool().main(["x", "0.0.1"]) == 1


def test_the_real_changelog_documents_the_current_version() -> None:
    root = Path(__file__).resolve().parents[1]
    version = (root / "package.json").read_text(encoding="utf-8")
    current = version.split('"version": "')[1].split('"')[0]
    text = (root / "CHANGELOG.md").read_text(encoding="utf-8")
    assert _tool().section(text, current) is not None
