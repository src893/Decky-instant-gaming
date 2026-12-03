#!/usr/bin/env bash
# One-shot developer setup: Python tooling, JS dependencies, git hooks.
set -euo pipefail
cd "$(dirname "$0")/.."
python -m pip install --require-hashes -r requirements-dev.txt
npm ci
pre-commit install
echo "Hooks installed. Run 'pre-commit run --all-files --hook-stage pre-push' to check everything."
