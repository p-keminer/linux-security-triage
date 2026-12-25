#!/usr/bin/env bash

source "$(dirname "${BASH_SOURCE[0]}")/lib/common.sh" || exit 1

if ! check_project_root; then
    print_error "Project root" "NOT AVAILABLE"
    exit 2
fi

if ! check_active_venv; then
    print_error "Triage virtual environment" "NOT ACTIVE"
    exit 3
fi

if ! check_uv_available; then
    print_error "uv" "NOT AVAILABLE"
    exit 4
fi

cd "$TRIAGE_ROOT" || exit 5

for PACKAGE in pytest pytest-cov ruff pre-commit build twine setuptools; do
    printf "\n%b------ %s ------%b\n" \
        "$BOLD" "$PACKAGE" "$RESET"

    for VERSION in 3.10 3.11 3.12; do
        printf "\n%bPython %s:%b\n" \
            "$BOLD" "$VERSION" "$RESET"

        uvx --python 3.12 pip@26.3.1 index versions "$PACKAGE" \
            --python-version "$VERSION" | tr "," "\n" | head -n 3
    done

    printf "\n%bInstalled:%b\n" "$BOLD" "$RESET"

    if ! uv pip show --python "$ACTUAL_VENV/bin/python" "$PACKAGE" \
        2>/dev/null | grep '^Version:'; then
        printf "Not installed\n"
    fi

    printf "\n"
done