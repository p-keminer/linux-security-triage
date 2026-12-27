#!/usr/bin/env bash

_triage_deactivate() {
  unset -f _triage_deactivate
  local script_dir library path=${VIRTUAL_ENV:-} arguments
  script_dir=$(dirname -- "${BASH_SOURCE[0]}") || return 2
  library="$script_dir/lib/common.sh"
  if [[ ! -r $library ]]; then
    printf '[ERROR] Cannot read the development library at %s.\n' "$library" >&2
    return 2
  fi

  (
    # shellcheck source=scripts/development/lib/common.sh
    source "$library" || exit 2
    if [[ ${BASH_SOURCE[0]} == "$0" ]]; then
      error "Deactivation must run in your current Bash session. Run: source scripts/development/deactivate.sh"
      exit 2
    fi
    if (($#)); then
      printf -v arguments ' %q' "$@"
      error "Deactivation takes no arguments (received:$arguments). Run deactivate-venv or source scripts/development/deactivate.sh to deactivate the current environment."
      exit 2
    fi
    if [[ -z $path ]]; then
      error "No virtual environment is active in this Bash session."
      exit 2
    fi
    root=$(get_project_root) || exit 2
    mode=${path##*/}
    mode=${mode#.venv-}
    if [[ $path != "$root/.venv-$mode" ]]; then
      error "Cannot deactivate $path through this project at $root. Use the deactivate command from that environment."
      exit 2
    fi
    select_venv "$root" "$mode" >/dev/null || exit 2
    if ! declare -F deactivate >/dev/null; then
      error "The shell has VIRTUAL_ENV=$path but no deactivate function. Open a new Bash session to reset the environment."
      exit 2
    fi
  ) || return 2

  if ! deactivate; then
    (
      # shellcheck source=scripts/development/lib/common.sh
      source "$library" || exit 2
      error "The deactivate function failed for $path. Check the error above."
    )
    return 1
  fi
  (
    # shellcheck source=scripts/development/lib/common.sh
    source "$library" || exit 2
    success "Deactivated ${path##*/} at $path."
  )
}

_triage_deactivate "$@"
