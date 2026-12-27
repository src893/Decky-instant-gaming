import importlib.util
import subprocess
from pathlib import Path
from types import ModuleType

import pytest

TOOL = Path(__file__).resolve().parents[1] / "tools" / "check_commit.py"


def _load() -> ModuleType:
    spec = importlib.util.spec_from_file_location("check_commit", TOOL)
    assert spec
    assert spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


check = _load()


@pytest.mark.parametrize(
    "subject",
    [
        "feature/i18n: 29 languages",
        "refactor/infrastructure: Reinforce architecture",
        "build/deps-dev: Bump javascript group",
        "Bump to 1.2.0",
        "Bump to v2.0.0-rc.1",
        "Merge branch 'main' into feature",
    ],
)
def test_accepted_subjects(subject: str) -> None:
    assert check.violation(subject) is None


@pytest.mark.parametrize(
    "subject",
    [
        "feature(i18n): conventional scope",
        "feature: no scope",
        "wip/thing: unknown type",
        "feat/i18n: the short form is refused",
        "feature/Thing: uppercase scope",
        "feature/i18n:missing space",
        "feature/i18n: ",
        "Harden plugin architecture",
        "Bump dependencies",
        "feature/x: " + "y" * 100,
    ],
)
def test_refused_subjects(subject: str) -> None:
    assert check.violation(subject)


def test_subject_skips_comments_and_blank_lines() -> None:
    assert check.subject_of("\n# comment\nfix/a: B  \n\nbody") == "fix/a: B"
    assert check.subject_of("# only comments") == ""


def test_hook_mode_reads_the_message_file(tmp_path: Path) -> None:
    good, bad = tmp_path / "good", tmp_path / "bad"
    good.write_text("fix/a: B\n", encoding="utf-8")
    bad.write_text("oops\n", encoding="utf-8")
    assert check.main(["x", str(good)]) == 0
    assert check.main(["x", str(bad)]) == 1


def test_subject_mode_checks_a_pull_request_title() -> None:
    assert check.main(["x", "--subject", "fix/a: Title"]) == 0
    assert check.main(["x", "--subject", "Fix a thing"]) == 1


def test_range_mode_checks_every_non_merge_commit(tmp_path: Path) -> None:
    def git(*args: str) -> None:
        subprocess.run(  # noqa: S603
            ["git", "-C", str(tmp_path), *args],  # noqa: S607
            check=True,
            capture_output=True,
        )

    git("init", "-q")
    git("config", "user.email", "t@example.test")
    git("config", "user.name", "T")
    git("commit", "-q", "--allow-empty", "-m", "fix/a: First")
    git("commit", "-q", "--allow-empty", "-m", "not valid")
    assert check.subjects_in("HEAD", tmp_path) == ["not valid", "fix/a: First"]
