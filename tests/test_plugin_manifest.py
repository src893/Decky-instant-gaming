import json
import tomllib
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
REQUIRED = ("name", "author", "flags", "api_version", "publish")


def _load(name: str) -> dict[str, Any]:
    data: dict[str, Any] = json.loads((ROOT / name).read_text(encoding="utf-8"))
    return data


def test_plugin_manifest_is_valid_json_with_required_fields() -> None:
    manifest = _load("plugin.json")
    assert all(key in manifest for key in REQUIRED)
    assert manifest["publish"]["description"].strip()
    assert manifest["publish"]["tags"]


def test_manifest_description_is_a_single_line() -> None:
    description = _load("plugin.json")["publish"]["description"]
    assert "\n" not in description


def test_package_license_matches_the_license_file() -> None:
    assert _load("package.json")["license"] == "BSD-3-Clause"
    assert "BSD 3-Clause" in (ROOT / "LICENSE").read_text(encoding="utf-8")


def test_every_manifest_declares_the_same_version() -> None:
    package = _load("package.json")["version"]
    lock = _load("package-lock.json")
    project = tomllib.loads((ROOT / "pyproject.toml").read_text("utf-8"))["project"]
    assert lock["version"] == lock["packages"][""]["version"] == package
    assert project["version"] == package


def test_package_names_its_repository_for_update_checkers() -> None:
    manifest = _load("package.json")
    slug = "src893/Decky-instant-gaming"
    assert manifest["repository"]["url"] == f"git+https://github.com/{slug}.git"
    assert manifest["homepage"].startswith(f"https://github.com/{slug}")
    assert manifest["bugs"]["url"] == f"https://github.com/{slug}/issues"
