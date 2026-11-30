import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REQUIRED = ("name", "author", "flags", "api_version", "publish")


def _load(name: str) -> dict:
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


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
