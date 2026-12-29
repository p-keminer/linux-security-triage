#!/usr/bin/env bash

script_dir=$(dirname -- "${BASH_SOURCE[0]}") || exit 2
# shellcheck source=scripts/development/lib/common.sh
source "$script_dir/lib/common.sh" || {
  printf '[ERROR] Cannot load the development library at %s.\n' "$script_dir/lib/common.sh" >&2
  exit 2
}

root=$(get_project_root) || exit 2
cd -- "$root" || {
  error "Cannot enter the project root at $root."
  exit 2
}
venv_path=$(select_venv "$root" "$@") || exit 2
require_tools "$venv_path/bin/ruff" "$venv_path/bin/shfmt" || exit 2

if ! "$venv_path/bin/ruff" format .; then
  error "Ruff could not format Python files in $root. Check the Ruff error above."
  exit 1
fi
success "Ruff formatted Python files in $root."

if ! format_shell "$venv_path" -w; then
  error "shfmt could not format Bash scripts under $root/scripts/development. Check the shfmt error above."
  exit 1
fi
success "shfmt formatted Bash scripts under $root/scripts/development."
