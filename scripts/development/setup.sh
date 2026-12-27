#!/usr/bin/env bash

script_dir=$(dirname -- "${BASH_SOURCE[0]}") || exit 2
# shellcheck source=scripts/development/lib/common.sh
source "$script_dir/lib/common.sh" || {
  printf '[ERROR] Cannot load the development library at %s.\n' "$script_dir/lib/common.sh" >&2
  exit 2
}

if (($# > 1)); then
  printf -v arguments ' %q' "$@"
  error "setup.sh accepts one optional Python version (received:$arguments). Run: bash scripts/development/setup.sh [310|311|312]"
  exit 2
fi
modes=("${TRIAGE_PYTHONS[@]}")
if (($#)); then
  modes=("$1")
fi

root=$(get_project_root) || exit 2
cd -- "$root" || {
  error "Cannot enter the project root at $root."
  exit 2
}
require_tools git || exit 2
sync_environments "${modes[@]}" || exit $?

# Git hooks are shared by all environments in this repository.
pre_commit="$root/.venv-${modes[-1]}/bin/pre-commit"
require_tools "$pre_commit" || exit 2
if ! "$pre_commit" install --install-hooks; then
  error "Could not install Git hooks in $root using $pre_commit. Check the pre-commit error above."
  exit 1
fi
success "Installed Git hooks for $root."

install_user_tools
