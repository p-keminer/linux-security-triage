#!/usr/bin/env bash

if [[ -z "${TRIAGE_ROOT:-}" ]]; then
    echo "Use source scripts/development/activate.sh to activate venv." >&2
    exit 1
fi

if [ "$VIRTUAL_ENV" != "$TRIAGE_ROOT/.venv" ]; then
  echo "Non venv active" >&2
  exit 2
fi

cd "$TRIAGE_ROOT" || exit 3

mkdir -p validation || exit 4

python -m pip check > validation/pip-check.txt 2> validation/pip-check-stderr.txt

ruff check > validation/ruff-check.txt 2> validation/ruff-check-stderr.txt

ruff check --statistics > validation/ruff-statistics.txt 2> validation/ruff-statistics-stderr.txt

ruff format --check > validation/ruff-format.txt 2> validation/ruff-format-stderr.txt

pytest > validation/pytest.txt 2> validation/pytest-stderr.txt

pytest --live > validation/pytest-live.txt 2> validation/pytest-live-stderr.txt