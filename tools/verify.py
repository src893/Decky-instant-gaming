"""Runs the quality gates of the repository locally, as the CI does.

python tools/verify.py                    # everything the CI runs
python tools/verify.py --fast             # lint, types, layers, commit names
python tools/verify.py --audit --codeql   # + dependency audit, CodeQL scan
python tools/verify.py --only tests       # one group (repeatable)
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
VENV_BIN = ROOT / ".venv" / "bin"
PYTHON = str(VENV_BIN / "python") if (VENV_BIN / "python").exists() else sys.executable
NODE_MIN = 22
SETUP_HINT = "run tools/setup_dev.sh (it creates .venv), or activate your virtualenv"
COVERAGE_MIN = 90.0
COVERAGE_MAX = 100.0
COVERAGE_REPORT = ROOT / "coverage.xml"
TAIL_LINES = 40
PERCENT = 100
STDERR_TAIL = 2000
CODEQL_LANGUAGES = ("python", "javascript-typescript")
OPTIONAL_GROUPS = frozenset({"audit", "codeql"})
BLOCKING_LEVELS = frozenset({"error", "warning"})


class Group(StrEnum):
    LINT = "lint"
    TESTS = "tests"
    FRONTEND = "frontend"
    COMMITS = "commits"
    AUDIT = "audit"
    CODEQL = "codeql"


class Outcome(StrEnum):
    PASSED = "PASS"
    FAILED = "FAIL"
    SKIPPED = "SKIP"


Check = Callable[[], tuple[bool, str]]


@dataclass(frozen=True, slots=True)
class Step:
    name: str
    group: Group
    argv: tuple[str, ...]
    env: Mapping[str, str] = field(default_factory=dict)
    check: Check | None = None
    skip: str | None = None


@dataclass(frozen=True, slots=True)
class Result:
    name: str
    outcome: Outcome
    seconds: float
    detail: str = ""


def coverage_window(report: Path = COVERAGE_REPORT) -> tuple[bool, str]:
    """The coverage ruleset: between COVERAGE_MIN and COVERAGE_MAX percent."""
    root = ET.parse(report).getroot()  # noqa: S314
    rate = float(root.get("line-rate", "0")) * PERCENT
    inside = COVERAGE_MIN <= rate <= COVERAGE_MAX
    window = f"{COVERAGE_MIN:g}-{COVERAGE_MAX:g} %"
    return inside, f"{rate:.2f} % of lines (required: {window})"


def describe_alert(result: Mapping[str, Any]) -> str:
    """One line for an alert: rule, place and message."""
    locations = result.get("locations") or [{}]
    physical = locations[0].get("physicalLocation", {})
    uri = physical.get("artifactLocation", {}).get("uri", "?")
    line = physical.get("region", {}).get("startLine", "?")
    message = result.get("message", {}).get("text", "")
    return f"{result.get('ruleId', '?')}  {uri}:{line}  {message}"


def blocking_alerts(sarif: Mapping[str, Any]) -> list[str]:
    """Alerts GitHub would raise: results at error or warning level."""
    runs = sarif.get("runs", [])
    results = [result for run in runs for result in run.get("results", [])]
    blocking = [r for r in results if r.get("level", "warning") in BLOCKING_LEVELS]
    return [describe_alert(result) for result in blocking]


def _suite(language: str) -> str:
    pack = language.split("-", maxsplit=1)[0]
    return f"codeql/{pack}-queries:codeql-suites/{pack}-code-scanning.qls"


def codeql_scan(language: str, workdir: Path) -> tuple[bool, str]:
    """Analyses the database built by the step and counts blocking alerts."""
    output = workdir / f"{language}.sarif"
    command = ["codeql", "database", "analyze", str(workdir / language)]
    command += ["--format=sarif-latest", f"--output={output}", _suite(language)]
    done = subprocess.run(command, cwd=ROOT, check=False, capture_output=True)  # noqa: S603
    if done.returncode:
        return False, done.stderr.decode(errors="replace")[-STDERR_TAIL:]
    alerts = blocking_alerts(json.loads(output.read_text(encoding="utf-8")))
    summary = f"{len(alerts)} alert(s) at error or warning level"
    return not alerts, "\n".join([summary, *alerts])


def lint_steps() -> list[Step]:
    lint, env = Group.LINT, {"PYTHONPATH": "py_modules"}
    sources = ("py_modules", "main.py", "tools")
    sizes = (PYTHON, "tools/check_sizes.py", *sources, "tests")
    constants = (PYTHON, "tools/check_constants.py", *sources)
    return [
        Step("ruff check", lint, ("ruff", "check", ".")),
        Step("ruff format", lint, ("ruff", "format", "--check", ".")),
        Step("mypy --strict", lint, ("mypy",)),
        Step("import-linter", lint, ("lint-imports",), env),
        Step("size limits", lint, sizes),
        Step("magic numbers", lint, constants),
    ]


def test_steps() -> list[Step]:
    pytest = (PYTHON, "-m", "pytest", "--cov-report=term-missing", "--cov-report=xml")
    return [Step("pytest + coverage", Group.TESTS, pytest, check=coverage_window)]


def node_verdict(version: str) -> tuple[bool, str]:
    """The JS tests need the Node major version the CI uses (jsdom, undici)."""
    major = version.strip().lstrip("v").split(".", maxsplit=1)[0]
    ok = major.isdigit() and int(major) >= NODE_MIN
    return (
        ok,
        f"Node {version.strip()} found, {NODE_MIN}+ required (nvm install {NODE_MIN})",
    )


def node_check() -> tuple[bool, str]:
    done = subprocess.run(
        ["node", "--version"],  # noqa: S607
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
        env=tool_environment({}),
    )
    return node_verdict(done.stdout)


def frontend_steps() -> list[Step]:
    names = ("lint", "typecheck", "test:js", "build")
    node = Step("node version", Group.FRONTEND, ("node", "--version"), check=node_check)
    npm = [
        Step(f"npm run {name}", Group.FRONTEND, ("npm", "run", "--silent", name))
        for name in names
    ]
    return [node, *npm]


def commit_steps(base: str | None) -> list[Step]:
    command = (PYTHON, "tools/check_commit.py", "--range", f"{base}..HEAD")
    reason = None if base else "no main branch to compare with"
    return [Step("commit names", Group.COMMITS, command, skip=reason)]


def audit_steps() -> list[Step]:
    pip = ("pip-audit", "--require-hashes", "-r", "requirements-dev.txt")
    npm = ("npm", "audit", "--omit=dev", "--audit-level=high")
    return [Step("pip-audit", Group.AUDIT, pip), Step("npm audit", Group.AUDIT, npm)]


def codeql_steps(workdir: Path) -> list[Step]:
    reason = None if shutil.which("codeql") else "CodeQL CLI not installed"
    return [_codeql_step(language, workdir, reason) for language in CODEQL_LANGUAGES]


def _codeql_step(language: str, workdir: Path, reason: str | None) -> Step:
    create = ["codeql", "database", "create", str(workdir / language)]
    create += [f"--language={language}", "--source-root=.", "--overwrite"]

    def scan() -> tuple[bool, str]:
        return codeql_scan(language, workdir)

    return Step(
        f"codeql {language}", Group.CODEQL, tuple(create), check=scan, skip=reason
    )


def tool_environment(extra: Mapping[str, str]) -> dict[str, str]:
    """The environment tools run in: the project's .venv first when it exists."""
    env = {**os.environ, **extra}
    if VENV_BIN.is_dir():
        env["PATH"] = f"{VENV_BIN}{os.pathsep}{env.get('PATH', '')}"
    return env


def _git(*args: str) -> str | None:
    done = subprocess.run(  # noqa: S603
        ["git", *args],  # noqa: S607
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    return done.stdout.strip() if done.returncode == 0 else None


def merge_base(explicit: str | None = None) -> str | None:
    """The commit your branch started from: what is about to be pushed."""
    for ref in (explicit, "origin/main", "main"):
        base = ref and _git("merge-base", "HEAD", ref)
        if base:
            return base
    return None


class Runner:
    def __init__(self, *, verbose: bool = False) -> None:
        self._verbose = verbose

    def run(self, step: Step) -> Result:
        start = time.monotonic()
        outcome, detail = self._execute(step)
        return Result(step.name, outcome, time.monotonic() - start, detail)

    def _execute(self, step: Step) -> tuple[Outcome, str]:
        if step.skip:
            return Outcome.SKIPPED, step.skip
        env = tool_environment(step.env)
        if shutil.which(step.argv[0], path=env["PATH"]) is None:
            return self._missing(step)
        done = subprocess.run(  # noqa: S603
            step.argv,
            cwd=ROOT,
            env=env,
            capture_output=not self._verbose,
            text=True,
            check=False,
        )
        if done.returncode:
            return Outcome.FAILED, _tail(done)
        return self._verdict(step)

    @staticmethod
    def _missing(step: Step) -> tuple[Outcome, str]:
        if step.group in OPTIONAL_GROUPS:
            return Outcome.SKIPPED, f"{step.argv[0]} is not installed (optional)"
        return Outcome.FAILED, f"{step.argv[0]} not found: {SETUP_HINT}"

    @staticmethod
    def _verdict(step: Step) -> tuple[Outcome, str]:
        if step.check is None:
            return Outcome.PASSED, ""
        ok, detail = step.check()
        return (Outcome.PASSED if ok else Outcome.FAILED), detail


def _tail(done: subprocess.CompletedProcess[str]) -> str:
    lines = f"{done.stdout or ''}{done.stderr or ''}".strip().splitlines()
    return "\n".join(lines[-TAIL_LINES:])


def select_groups(args: argparse.Namespace) -> set[Group]:
    if args.only:
        return {Group(name) for name in args.only}
    groups = {Group.LINT, Group.COMMITS}
    if not args.fast:
        groups |= {Group.TESTS, Group.FRONTEND}
    if args.audit:
        groups.add(Group.AUDIT)
    if args.codeql:
        groups.add(Group.CODEQL)
    return groups


def build_steps(groups: set[Group], base: str | None, workdir: Path) -> list[Step]:
    every = [
        *lint_steps(),
        *test_steps(),
        *frontend_steps(),
        *commit_steps(base),
        *audit_steps(),
        *codeql_steps(workdir),
    ]
    return [step for step in every if step.group in groups]


def report(result: Result) -> None:
    line = f"{result.outcome.value}  {result.name} ({result.seconds:.1f} s)"
    detail = f"\n{result.detail}" if result.detail else ""
    sys.stdout.write(f"{line}{detail}\n")


def parser() -> argparse.ArgumentParser:
    cli = argparse.ArgumentParser(description="Run the repository's quality gates.")
    cli.add_argument("--fast", action="store_true", help="lint and commit names only")
    cli.add_argument("--audit", action="store_true", help="add the dependency audit")
    cli.add_argument("--codeql", action="store_true", help="add a local CodeQL scan")
    cli.add_argument("--only", action="append", choices=[g.value for g in Group])
    cli.add_argument("--base", help="revision your commits start from")
    cli.add_argument(
        "--fail-fast", action="store_true", help="stop at the first failure"
    )
    cli.add_argument("-v", "--verbose", action="store_true", help="stream tool output")
    return cli


def main(argv: Sequence[str]) -> int:
    args = parser().parse_args(argv)
    with tempfile.TemporaryDirectory() as tmp:
        steps = build_steps(select_groups(args), merge_base(args.base), Path(tmp))
        runner, results = Runner(verbose=args.verbose), []
        for step in steps:
            results.append(runner.run(step))
            report(results[-1])
            if args.fail_fast and results[-1].outcome is Outcome.FAILED:
                break
    failed = [r.name for r in results if r.outcome is Outcome.FAILED]
    sys.stdout.write(
        f"\n{'FAILED: ' + ', '.join(failed) if failed else 'All gates passed.'}\n"
    )
    return int(bool(failed))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
