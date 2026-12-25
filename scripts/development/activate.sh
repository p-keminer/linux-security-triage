#!/usr/bin/env bash

if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then
    echo "Use source to execute this script." >&2
    exit 1
fi

source "$(dirname "${BASH_SOURCE[0]}")/lib/common.sh" || return 1

if ! check_argument_count "$@"; then
    print_error "Arguments" "INVALID"
    return 2
fi

MODE="${1:-312}"

if ! check_python_version "$MODE"; then
    print_error "Python version $MODE" "INVALID"
    return 3
fi

if ! PROJECT_ROOT=$(get_project_root); then
    print_error "Project root" "NOT AVAILABLE"
    return 4
fi

if ! EXPECTED_VENV=$(get_venv_path "$MODE"); then
    print_error "Virtual environment path" "INVALID"
    return 5
fi

if ! check_venv_exists "$EXPECTED_VENV"; then
    print_error "$EXPECTED_VENV" "NOT AVAILABLE"
    return 6
fi

if ! source "$EXPECTED_VENV/bin/activate"; then
    print_error "$EXPECTED_VENV" "ACTIVATION FAILED"
    return 7
fi

TRIAGE_ROOT="$PROJECT_ROOT"
ACTUAL_VENV="$EXPECTED_VENV"
UV_PROJECT_ENVIRONMENT="$ACTUAL_VENV"

export TRIAGE_ROOT ACTUAL_VENV UV_PROJECT_ENVIRONMENT

print_success "$ACTUAL_VENV" "ACTIVE"

printf "\n%bEXPORTED VARIABLES%b\n" "$BOLD" "$RESET"

printf "  %b%-22s%b -> %s\n" \
    "$BOLD" "TRIAGE_ROOT" "$RESET" "$TRIAGE_ROOT"

printf "  %b%-22s%b -> %s\n" \
    "$BOLD" "ACTUAL_VENV" "$RESET" "$ACTUAL_VENV"

printf "  %b%-22s%b -> %s\n" \
    "$BOLD" "UV_PROJECT_ENVIRONMENT" "$RESET" "$UV_PROJECT_ENVIRONMENT"

unset MODE PROJECT_ROOT EXPECTED_VENV

return 0