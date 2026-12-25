#!/usr/bin/env bash

source "$(dirname "${BASH_SOURCE[0]}")/lib/common.sh" || exit 1

if ! check_setup_requirements; then
  exit 2
fi

for MODE in {310,311,312}; do

  if ! EXPECTED_VENV=$(get_venv_path "$MODE"); then
    print_error "Expected 312, 311, 310 got $MODE" "INVALID ARGUMENT"
    exit 3
  fi

  VERSION=$(create_python_version "$MODE")
  if ! create_venv "$EXPECTED_VENV" "$VERSION"; then
    print_error "uv sync $VERSION" "FAILED"
    exit 4
  fi

  print_success "uv sync $VERSION" "SUCCESS"

done

exit 0
