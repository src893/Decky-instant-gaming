import json
import zipfile
from pathlib import Path

import pytest
from tools import package
from tools.package import (
    INCLUDED,
    LOCALES_PATH,
    PLUGIN_DIR,
    REQUIRED_LOCALES,
    ROOT,
    PluginArchive,
)


@pytest.fixture
def project(tmp_path: Path) -> Path:
    for name in INCLUDED:
        if name in {"dist", "py_modules"}:
            continue
        (tmp_path / name).write_text("x", encoding="utf-8")
    (tmp_path / "package.json").write_text(json.dumps({"version": "9.9.9"}))
    (tmp_path / "dist").mkdir()
    (tmp_path / "dist" / "index.js").write_text("js", encoding="utf-8")
    pkg = tmp_path / "py_modules" / "decky_ig"
    (pkg / "__pycache__").mkdir(parents=True)
    (pkg / "__pycache__" / "m.cpython-311.pyc").write_bytes(b"\0")
    (pkg / "m.py").write_text("print()", encoding="utf-8")
    (pkg / "stale.pyc").write_bytes(b"\0")
    return tmp_path


def _names(archive: Path) -> list[str]:
    with zipfile.ZipFile(archive) as zf:
        return zf.namelist()


def test_archive_has_a_single_plugin_folder_at_its_root(project: Path) -> None:
    target = PluginArchive(project).write(project / "out" / "p.zip")
    names = _names(target)
    assert names
    assert all(name.startswith(f"{PLUGIN_DIR}/") for name in names)


def test_archive_ships_runtime_files_and_skips_bytecode(project: Path) -> None:
    names = _names(PluginArchive(project).write(project / "p.zip"))
    assert f"{PLUGIN_DIR}/main.py" in names
    assert f"{PLUGIN_DIR}/dist/index.js" in names
    assert f"{PLUGIN_DIR}/py_modules/decky_ig/m.py" in names
    assert not [n for n in names if "__pycache__" in n or n.endswith(".pyc")]


def test_archive_is_reproducible(project: Path) -> None:
    first = PluginArchive(project).write(project / "a.zip").read_bytes()
    second = PluginArchive(project).write(project / "b.zip").read_bytes()
    assert first == second


def test_missing_build_output_is_reported(project: Path) -> None:
    (project / "dist" / "index.js").unlink()
    (project / "dist").rmdir()
    assert PluginArchive(project).missing() == ["dist"]


def test_version_comes_from_package_json(project: Path) -> None:
    assert PluginArchive(project).version() == "9.9.9"


def test_repository_contains_every_source_file_of_the_archive() -> None:
    assert set(PluginArchive(ROOT).missing()) <= {"dist"}


def _generated(tmp_path: Path) -> Path:
    generated = tmp_path / "generated"
    generated.mkdir()
    for name in REQUIRED_LOCALES:
        (generated / f"{name}.json").write_text("{}", encoding="utf-8")
    return generated


def _with_english(project: Path) -> Path:
    locales = project / "py_modules" / "decky_ig" / "assets" / "locales"
    locales.mkdir(parents=True)
    (locales / "english.json").write_text("{}", encoding="utf-8")
    return locales


def test_every_generated_locale_is_required(project: Path) -> None:
    _with_english(project)
    missing = PluginArchive(project).missing_locales()
    assert "french" in missing
    assert "latam" in missing
    assert "english" not in missing


def test_generated_locales_from_another_folder_complete_the_archive(
    project: Path, tmp_path: Path
) -> None:
    _with_english(project)
    generated = tmp_path / "generated"
    generated.mkdir()
    for name in REQUIRED_LOCALES:
        (generated / f"{name}.json").write_text(
            '{"from": "generated"}', encoding="utf-8"
        )
    archive = PluginArchive(project, generated)
    assert archive.missing_locales() == []
    names = _names(archive.write(project / "p.zip"))
    assert f"{PLUGIN_DIR}/{LOCALES_PATH}/french.json" in names


def test_the_repository_copy_of_a_locale_wins(project: Path, tmp_path: Path) -> None:
    _with_english(project)
    generated = tmp_path / "generated"
    generated.mkdir()
    (generated / "english.json").write_text("{}", encoding="utf-8")
    entries = PluginArchive(project, generated).entries()
    assert entries[f"{LOCALES_PATH}/english.json"].parent.name == "locales"
    assert project in entries[f"{LOCALES_PATH}/english.json"].parents


def test_main_refuses_to_package_without_every_locale(
    project: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _with_english(project)
    monkeypatch.setattr(package, "ROOT", project)
    assert package.main([str(project / "out")]) == 1
    assert "missing locales" in capsys.readouterr().err


def test_main_reports_a_missing_build(
    project: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    (project / "dist" / "index.js").unlink()
    (project / "dist").rmdir()
    monkeypatch.setattr(package, "ROOT", project)
    assert package.main([str(project / "out")]) == 1
    assert "npm run build" in capsys.readouterr().err


def test_main_packages_when_everything_is_there(
    project: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _with_english(project)
    generated = _generated(tmp_path)
    monkeypatch.setattr(package, "ROOT", project)
    out = project / "out"
    assert package.main([str(out), "--locales", str(generated)]) == 0
    assert (out / "Decky-instant-gaming.zip").exists()
    assert "v9.9.9" in capsys.readouterr().out
