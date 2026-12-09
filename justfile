# Terma KTX 4 Blue — project recipes. Python target comes from pyproject.toml.

default:
    @just --list

# Install / update the dev environment (.venv).
sync:
    uv sync

# Ruff lint + format, then ruff and ty checks (`just py-check check` = report only).
py-check MODE="fix":
    #!/usr/bin/env bash
    set -euo pipefail
    if [[ "{{MODE}}" == "fix" ]]; then
        uv run --quiet ruff check --fix .
        uv run --quiet ruff format .
    elif [[ "{{MODE}}" != "check" ]]; then
        echo "MODE must be 'fix' or 'check', got '{{MODE}}'" >&2
        exit 1
    fi
    uv run --quiet ruff check .
    uv run --quiet ruff format --check .
    uv run --quiet ty check

# Run the test suite.
test *ARGS:
    uv run --quiet pytest {{ARGS}}
