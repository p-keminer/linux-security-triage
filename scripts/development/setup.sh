#!/usr/bin/env bash

source "$(dirname "${BASH_SOURCE[0]}")/lib/common.sh" || exit 1

if ! check_setup_requirements; then
  exit 2
fi

if [ "$#" -eq 0 ]; then

  FAILED=0
  for VERSION in {310,311,312}; do
    if ! setup_venv "$VERSION"; then
      FAILED=3
    fi
  done
  exit $FAILED

elif [ "$#" -eq 1 ]; then

  if setup_venv "$1"; then
     exit 0
  else
     exit 4
  fi

fi

print_error "Expected a 312, 311, 310 or no argument for creating all venvs, got $*" "INVALID ARGUMENT: "
exit 5