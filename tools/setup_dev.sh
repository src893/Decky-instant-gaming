#!/usr/bin/env bash
# One-shot developer setup: Python tooling, JS dependencies, git hooks.
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ -z "${VIRTUAL_ENV:-}" ]]; then
  python -m venv .venv
  # shellcheck disable=SC1091
  source .venv/bin/activate
fi
python -m pip install --require-hashes -r requirements-dev.txt
npm ci
pre-commit install
python -m tools.fetch_locales || echo "No generated locales yet: the plugin falls back to English."
echo "Hooks installed. Run 'python tools/verify.py' before pushing to check what the CI checks."
