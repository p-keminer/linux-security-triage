#!/usr/bin/env bash

if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then
    echo "Use source to execute this script." >&2
    exit 1
fi

TRIAGE_ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd -P)

if [ -z "$TRIAGE_ROOT" ]; then
  echo "Unable to determine project root">&2
  return 1
fi

VENV_ACTIVATE="$TRIAGE_ROOT/.venv/bin/activate"
if [ ! -f "$VENV_ACTIVATE" ]; then
  echo "No venv available">&2
  return 2
fi

export TRIAGE_ROOT
source "$VENV_ACTIVATE" && echo "VENV ACTIVE"