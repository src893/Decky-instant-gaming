import subprocess
from pathlib import Path

import pytest
from tools import fetch_locales

IDENTITY = ["-c", "user.name=t", "-c", "user.email=t@example.com"]


def git(root: Path, *arguments: str) -> None:
    command = ["git", *IDENTITY, "-C", str(root), *arguments]
    subprocess.run(command, check=True, capture_output=True)  # noqa: S603


@pytest.fixture
def remote(tmp_path: Path) -> Path:
    source = tmp_path / "remote"
    source.mkdir()
    git(source, "init", "-q", "-b", "main")
    git(source, "commit", "-q", "--allow-empty", "-m", "main")
    git(source, "checkout", "-q", "--orphan", "i18n")
    (source / "french.json").write_text('{"qam": {}}', encoding="utf-8")
    (source / "english.json").write_text("{}", encoding="utf-8")
    (source / "notes.txt").write_text("ignored", encoding="utf-8")
    git(source, "add", "-A")
    git(source, "commit", "-q", "-m", "locales")
    return source


def clone(tmp_path: Path, remote: Path) -> Path:
    work = tmp_path / "work"
    git(tmp_path, "clone", "-q", str(remote), str(work))
    return work


def test_fetch_writes_the_generated_locales_but_not_the_snapshot(
    tmp_path: Path, remote: Path
) -> None:
    work, out = clone(tmp_path, remote), tmp_path / "out"
    assert fetch_locales.fetch(work, out) == ["french.json"]
    assert (out / "french.json").read_text(encoding="utf-8") == '{"qam": {}}'
    assert not (out / "english.json").exists()
    assert not (out / "notes.txt").exists()


def test_fetch_fails_when_the_branch_does_not_exist(tmp_path: Path) -> None:
    empty = tmp_path / "empty"
    empty.mkdir()
    git(empty, "init", "-q", "-b", "main")
    git(empty, "commit", "-q", "--allow-empty", "-m", "main")
    work = clone(tmp_path, empty)
    with pytest.raises(subprocess.CalledProcessError):
        fetch_locales.fetch(work, tmp_path / "out")


def test_main_reports_a_missing_branch(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def fail(_root: Path, _out: Path) -> list[str]:
        raise subprocess.CalledProcessError(1, "git", stderr=b"no such branch")

    monkeypatch.setattr(fetch_locales, "fetch", fail)
    assert fetch_locales.main() == 1
    assert "no such branch" in capsys.readouterr().err


def test_main_reports_the_written_locales(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(fetch_locales, "fetch", lambda _root, _out: ["a.json"])
    assert fetch_locales.main() == 0
    assert "1 locale(s)" in capsys.readouterr().out
