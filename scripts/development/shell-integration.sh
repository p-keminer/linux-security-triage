# shellcheck shell=bash

if [[ ${BASH_SOURCE[0]} == "$0" ]]; then
  (
    # shellcheck source=scripts/development/lib/common.sh
    source "$(dirname -- "${BASH_SOURCE[0]}")/lib/common.sh" || exit 2
    error "Shell functions must be loaded in your current Bash session. Run: source scripts/development/shell-integration.sh"
  )
  exit 2
fi

if ! TRIAGE_SCRIPTS_DIR=$(
  unset CDPATH
  script_dir=$(dirname -- "${BASH_SOURCE[0]}") || exit 2
  cd -P -- "$script_dir" && pwd -P
); then
  printf '[ERROR] Cannot locate the development scripts from %s.\n' "${BASH_SOURCE[0]}" >&2
  return 2
fi

setup-venv() {
  bash "$TRIAGE_SCRIPTS_DIR/setup.sh" "$@"
}

setup-venvs() {
  setup-venv "$@"
}

activate-venv() {
  # shellcheck source=scripts/development/activate.sh
  source "$TRIAGE_SCRIPTS_DIR/activate.sh" "$@"
}

deactivate-venv() {
  # shellcheck source=scripts/development/deactivate.sh
  source "$TRIAGE_SCRIPTS_DIR/deactivate.sh" "$@"
}
