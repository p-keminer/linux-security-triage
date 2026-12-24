#!/usr/bin/env bash

if [[ -z "${TRIAGE_ROOT:-}" ]]; then
    echo "Use source scripts/development/activate.sh to activate venv." >&2
    exit 1
fi

if [ "$VIRTUAL_ENV" != "$TRIAGE_ROOT/.venv" ]; then
    echo "No venv active" >&2
    exit 2
fi

cd "$TRIAGE_ROOT" || exit 3

for PACKAGE in pytest pytest-cov ruff pre-commit build twine setuptools; do
  printf "\n------ %s -------\n" $PACKAGE
  printf "\nPython 3.10:\n"
  pip index versions "$PACKAGE" --python-version 3.10 | tr "," "\n" | head -n 3
  printf "\nPython 3.12:\n"
  pip index versions "$PACKAGE" --python-version 3.12 | tr "," "\n" | head -n 3
  echo
  pip index versions "$PACKAGE" | grep -iE "installed"
  printf "\n"
done
