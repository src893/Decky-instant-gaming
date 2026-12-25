import argparse
import importlib.util
import sys
from pathlib import Path
from types import ModuleType

import pytest

TOOL = Path(__file__).resolve().parents[1] / "tools" / "verify.py"


def _load() -> ModuleType:
    spec = importlib.util.spec_from_file_location("verify", TOOL)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["verify"] = module
    spec.loader.exec_module(module)
    return module


verify = _load()


def _report(tmp_path: Path, rate: float) -> Path:
    path = tmp_path / "coverage.xml"
    path.write_text(f'<coverage line-rate="{rate}"></coverage>', encoding="utf-8")
    return path


@pytest.mark.parametrize(
    ("rate", "expected"),
    [(0.89, False), (0.90, True), (0.986, True), (1.0, True), (1.01, False)],
)
def test_coverage_must_stay_inside_the_ruleset_window(
    tmp_path: Path, rate: float, *, expected: bool
) -> None:
    ok, detail = verify.coverage_window(_report(tmp_path, rate))
    assert ok is expected
    assert "% of lines" in detail


def test_only_error_and_warning_alerts_block() -> None:
    sarif = {"runs": [{"results": [{"level": "error"}, {}, {"level": "note"}]}]}
    assert len(verify.blocking_alerts(sarif)) == 2
    assert verify.blocking_alerts({}) == []


def test_an_alert_is_described_with_its_rule_place_and_message() -> None:
    alert = {
        "ruleId": "js/xss",
        "message": {"text": "Unsafe"},
        "locations": [
            {
                "physicalLocation": {
                    "artifactLocation": {"uri": "src/a.ts"},
                    "region": {"startLine": 7},
                }
            }
        ],
    }
    assert verify.describe_alert(alert) == "js/xss  src/a.ts:7  Unsafe"
    assert verify.describe_alert({}) == "?  ?:?  "


def _args(**options: object) -> argparse.Namespace:
    defaults: dict[str, object] = {
        "only": None,
        "fast": False,
        "audit": False,
        "codeql": False,
    }
    return argparse.Namespace(**{**defaults, **options})


def test_default_groups_mirror_the_ci() -> None:
    names = {g.value for g in verify.select_groups(_args())}
    assert names == {"lint", "commits", "tests", "frontend"}


def test_fast_audit_codeql_and_only_change_the_groups() -> None:
    fast = {g.value for g in verify.select_groups(_args(fast=True))}
    assert fast == {"lint", "commits"}
    more = {g.value for g in verify.select_groups(_args(audit=True, codeql=True))}
    assert {"audit", "codeql"} <= more
    assert {g.value for g in verify.select_groups(_args(only=["tests"]))} == {"tests"}


def test_commit_names_are_skipped_without_a_base_branch() -> None:
    [step] = verify.commit_steps(None)
    assert step.skip
    [step] = verify.commit_steps("abc123")
    assert step.argv[-1] == "abc123..HEAD"
    assert step.skip is None


def test_codeql_is_skipped_when_the_cli_is_missing(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(verify.shutil, "which", lambda _name: None)
    steps = verify.codeql_steps(tmp_path)
    assert [s.name for s in steps] == [
        "codeql python",
        "codeql javascript-typescript",
    ]
    assert all(step.skip for step in steps)


def _step(code: str, check: object = None, skip: str | None = None) -> object:
    argv = (sys.executable, "-c", code)
    return verify.Step("demo", verify.Group.LINT, argv, check=check, skip=skip)


def test_runner_reports_passed_failed_skipped_and_missing_tools() -> None:
    runner = verify.Runner()
    assert runner.run(_step("pass")).outcome is verify.Outcome.PASSED
    failed = runner.run(_step("import sys; print('boom'); sys.exit(3)"))
    assert failed.outcome is verify.Outcome.FAILED
    assert "boom" in failed.detail
    assert runner.run(_step("pass", skip="why")).outcome is verify.Outcome.SKIPPED
    missing = verify.Step("x", verify.Group.LINT, ("no-such-tool-xyz",))
    assert runner.run(missing).outcome is verify.Outcome.FAILED
    optional = verify.Step("x", verify.Group.AUDIT, ("no-such-tool-xyz",))
    assert runner.run(optional).outcome is verify.Outcome.SKIPPED


def test_runner_applies_the_post_run_check() -> None:
    runner = verify.Runner()
    bad = runner.run(_step("pass", check=lambda: (False, "too low")))
    assert bad.outcome is verify.Outcome.FAILED
    assert bad.detail == "too low"
    good = runner.run(_step("pass", check=lambda: (True, "fine")))
    assert good.outcome is verify.Outcome.PASSED


def test_main_returns_one_when_a_gate_fails(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    steps = [_step("pass"), _step("import sys; sys.exit(1)")]
    monkeypatch.setattr(verify, "build_steps", lambda *_args: steps)
    monkeypatch.setattr(verify, "merge_base", lambda _explicit=None: None)
    assert verify.main(["--fast"]) == 1
    assert "FAILED" in capsys.readouterr().out
    monkeypatch.setattr(verify, "build_steps", lambda *_args: steps[:1])
    assert verify.main(["--fast"]) == 0


@pytest.mark.parametrize(
    ("version", "expected"),
    [("v20.20.1\n", False), ("v22.0.0", True), ("v24.1.0\n", True), ("", False)],
)
def test_node_must_be_the_major_version_of_the_ci(
    version: str, *, expected: bool
) -> None:
    ok, detail = verify.node_verdict(version)
    assert ok is expected
    assert "22+" in detail


def test_the_project_virtualenv_comes_first_on_the_path(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(verify, "VENV_BIN", tmp_path)
    env = verify.tool_environment({"X": "1"})
    assert env["PATH"].startswith(str(tmp_path))
    assert env["X"] == "1"
    monkeypatch.setattr(verify, "VENV_BIN", tmp_path / "missing")
    assert not verify.tool_environment({})["PATH"].startswith(str(tmp_path))
