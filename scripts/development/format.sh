#!/usr/bin/env bash

source "$(dirname "${BASH_SOURCE[0]}")/lib/common.sh" || exit 1

if ! check_validation_requirements; then
  print_error "validation requirements" "NOT MATCH"
  exit 2
fi

if ! check_change_to_project_root; then
  exit 3
fi

if ! ruff format .; then
  print_error "ruff format" "FAILED"
  exit 4
fi

print_success "ruff format" "SUCCESS"

if ! shfmt "${SHFMT_ARGS[@]}" -w scripts/development/; then
  print_error "shfmt format" "FAILED"
  exit 5
fi

print_success "shfmt format" "SUCCESS"
exit 0
