#!/usr/bin/env bash

_triage_activate() {
  unset -f _triage_activate
  local script_dir library path mode=${1-312} arguments
  script_dir=$(dirname -- "${BASH_SOURCE[0]}") || return 2
  library="$script_dir/lib/common.sh"
  if [[ ! -r $library ]]; then
    printf '[ERROR] Cannot read the development library at %s.\n' "$library" >&2
    return 2
  fi

  # Load the library only in subshells to preserve the calling shell.
  path=$(
    # shellcheck source=scripts/development/lib/common.sh
    source "$library" || exit 2
    if [[ ${BASH_SOURCE[0]} == "$0" ]]; then
      error "Activation must run in your current Bash session. Run: source scripts/development/activate.sh [310|311|312]"
      exit 2
    fi
    if (($# > 1)); then
      printf -v arguments ' %q' "$@"
      error "Activation accepts one optional Python version (received:$arguments). Run: activate-venv [310|311|312] or source scripts/development/activate.sh [310|311|312]"
      exit 2
    fi
    root=$(get_project_root) || exit 2
    venv_path=$(select_venv "$root" "$mode") || exit 2
    if [[ ! -r $venv_path/bin/activate ]]; then
      error "Cannot read $venv_path/bin/activate. Inspect or recreate the environment before activating it."
      exit 2
    fi
    printf '%s\n' "$venv_path"
  ) || return 2

  # shellcheck disable=SC1091
  if ! source "$path/bin/activate" || [[ ${VIRTUAL_ENV:-} != "$path" ]]; then
    (
      # shellcheck source=scripts/development/lib/common.sh
      source "$library" || exit 2
      error "Could not activate $path using $path/bin/activate. Check the activation file."
    )
    return 1
  fi
  (
    # shellcheck source=scripts/development/lib/common.sh
    source "$library" || exit 2
    success "Activated .venv-$mode at $path."
  )
}

_triage_activate "$@"
