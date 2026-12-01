import json
import zipfile
from pathlib import Path

import pytest
from tools.package import INCLUDED, PLUGIN_DIR, ROOT, PluginArchive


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
