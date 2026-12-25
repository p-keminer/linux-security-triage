#!/usr/bin/env bash

source "$(dirname "${BASH_SOURCE[0]}")/lib/common.sh" || exit 1

if ! check_full_requirements; then
  print_error "validation requirements" "NOT MATCH"
  exit 2
fi

if ! mkdir -p validation; then
  print_error "could not create validation/" "FAILED"
  exit 4
fi

export UV_PROJECT_ENVIRONMENT="$ACTUAL_VENV"

COUNT=0

printf "\n%bVALIDATION%b\n" "$BOLD" "$RESET"

printf "\n%bchecking REQUIREMENTS%b\n" "$BOLD" "$RESET"

if uv pip check --python "$ACTUAL_VENV/bin/python" \
  >validation/requirements.txt 2>&1; then
  print_success "requirements" "SUCCEEDED"
  rm -f validation/requirements.txt
else
  print_error "requirements" "FAILED"
  COUNT=$((COUNT + 1))
fi

if uv sync --check --locked --python "$ACTUAL_VENV/bin/python" \
  >validation/lock.txt 2>&1; then
  print_success "lock" "SUCCEEDED"
  rm -f validation/lock.txt
else
  print_error "lock" "FAILED"
  COUNT=$((COUNT + 1))
fi

printf "\n%bchecking RUFF%b\n" "$BOLD" "$RESET"

if ruff check . >validation/ruff-check.txt 2>&1; then
  print_success "ruff check" "SUCCEEDED"
  rm -f validation/ruff-check.txt
else
  ruff check . --statistics >>validation/ruff-check.txt 2>&1
  print_error "ruff check" "FAILED"
  COUNT=$((COUNT + 1))
fi

if ruff format --check . >validation/ruff-format.txt 2>&1; then
  print_success "ruff format check" "SUCCEEDED"
  rm -f validation/ruff-format.txt
else
  print_error "ruff format check" "FAILED"
  COUNT=$((COUNT + 1))
fi

printf "\n%bchecking SHFMT%b\n" "$BOLD" "$RESET"

if shfmt "${SHFMT_ARGS[@]}" -d scripts/development/ >validation/shfmt-check.txt 2>&1; then
  print_success "shfmt format check" "SUCCEEDED"
  rm -f validation/shfmt-check.txt
else
  print_error "shfmt format check" "FAILED"
  COUNT=$((COUNT + 1))
fi

printf "\n%bexecuting TESTS (${ACTUAL_VENV##*/})%b\n" "$BOLD" "$RESET"

if python -m pytest >validation/pytest.txt 2>&1; then
  print_success "pytest" "SUCCEEDED"
  rm -f validation/pytest.txt
else
  print_error "pytest" "FAILED"
  COUNT=$((COUNT + 1))
fi

printf "\n%bexecuting LIVE TESTS (${ACTUAL_VENV##*/})%b\n" "$BOLD" "$RESET"

if python -m pytest --live >validation/pytest-live.txt 2>&1; then
  print_success "pytest live" "SUCCEEDED"
  rm -f validation/pytest-live.txt
else
  print_error "pytest live" "FAILED"
  COUNT=$((COUNT + 1))
fi

printf "\n%bRESULT%b\n" "$BOLD" "$RESET"

if [ "$COUNT" -ne 0 ]; then
  print_error "$COUNT validation checks" "FAILED"
  printf "Reports: %s/validation/\n" "$TRIAGE_ROOT"
  exit 6
fi

rm -rf validation

print_success "Validation" "SUCCEEDED"

exit 0
