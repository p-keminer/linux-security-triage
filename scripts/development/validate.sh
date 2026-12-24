#!/usr/bin/env bash

BOLD='\033[1m'
GREEN='\033[1;32m'
RED='\033[1;31m'
RESET='\033[0m'

if [[ -z "${TRIAGE_ROOT:-}" ]]; then
    echo "Use source scripts/development/activate.sh to activate venv." >&2
    exit 1
fi

if [ "$VIRTUAL_ENV" != "$TRIAGE_ROOT/.venv" ]; then
    echo "Non venv active" >&2
    exit 2
fi

cd "$TRIAGE_ROOT" || exit 3

printf "starting %bVALIDATION%b..\n" "$BOLD" "$RESET"
mkdir -p validation || exit 4
printf "validation/ created.\n\n"

count=0

printf "checking %bREQUIREMENTS%b..\n" "$BOLD" "$RESET"
if ! python -m pip check; then
    (( count++ ))
fi
printf "\n"

RUFF_CHECK="validation/ruff-check.txt"
printf "checking %bRUFF%b..\n" "$BOLD" "$RESET"
if ! ruff check > "$RUFF_CHECK"; then
    printf "linter %bFAILED%b, creating summary too.\n" "$RED" "$RESET"
    ruff check --statistics >> "$RUFF_CHECK"
    (( count++ ))
else
    printf "linter %bSUCCEEDED%b.\n" "$GREEN" "$RESET"
    rm -f "$RUFF_CHECK"
fi

RUFF_FORMAT="validation/ruff-format.txt"
if ! ruff format --check > "$RUFF_FORMAT"; then
    printf "formatter %bFAILED%b, created %s.\n\n" "$RED" "$RESET" "$RUFF_FORMAT"
    (( count++ ))
else
    rm -f "$RUFF_FORMAT"
    printf "formatter %bSUCCEEDED%b.\n\n" "$GREEN" "$RESET"
fi

PYTEST="validation/pytest.txt"
printf "executing %bTESTS%b..\n" "$BOLD" "$RESET"
if ! pytest > "$PYTEST"; then
    printf "tests %bFAILED%b, created %s.\n\n" "$RED" "$RESET" "$PYTEST"
    (( count++ ))
else
    rm -f "$PYTEST"
    printf "tests %bSUCCEEDED%b.\n\n" "$GREEN" "$RESET"
fi

PY_LIVE_TEST="validation/pytest-live.txt"
printf "executing %bLIVE TESTS%b..\n" "$BOLD" "$RESET"
if ! pytest --live > "$PY_LIVE_TEST"; then
    printf "live tests %bFAILED%b, created %s.\n\n" "$RED" "$RESET" "$PY_LIVE_TEST"
    (( count++ ))
else
    rm -f "$PY_LIVE_TEST"
    printf "live tests %bSUCCEEDED%b.\n\n" "$GREEN" "$RESET"
fi

if (( count )); then
    printf "done, %s validations %bFAILED%b.\n" "$count" "$RED" "$RESET"
    exit 5
else
    printf "all validations %bSUCCEEDED%b, removing validation/.\n" "$GREEN" "$RESET"
    rm -rf validation
    exit 0
fi