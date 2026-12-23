#!/usr/bin/env bash

if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then
    echo "Use source to execute this script." >&2
    exit 1
fi

if [ "$VIRTUAL_ENV" != "$TRIAGE_ROOT/.venv" ]; then
  echo "Non venv active" >&2
  return 2
fi

if ! declare -F deactivate >/dev/null; then
  echo "deactivate not available" >&2
  return 3
fi

deactivate && echo "VENV INACTIVE"
unset TRIAGE_ROOT VENV_ACTIVATE
