#!/usr/bin/env bash

cd "$TRIAGE_ROOT" || {
  echo "Use source scripts/development/activate.sh first" >&2 && exit 1
}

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
