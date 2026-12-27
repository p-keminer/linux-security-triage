#!/usr/bin/env bash

script_dir=$(dirname -- "${BASH_SOURCE[0]}") || exit 2
# shellcheck source=scripts/development/lib/common.sh
source "$script_dir/lib/common.sh" || {
  printf '[ERROR] Cannot load the development library at %s.\n' "$script_dir/lib/common.sh" >&2
  exit 2
}

require_no_args "$@" || exit 2

root=$(get_project_root) || exit 2
cd -- "$root" || {
  error "Cannot enter the project root at $root."
  exit 2
}
venv_path=$(select_venv "$root") || exit 2
require_tools uv uvx || exit 2

available_versions() {
  local package=$1 version=$2 output status line first second third rest
  output=$(env -u VIRTUAL_ENV -u UV_PROJECT_ENVIRONMENT LC_ALL=C uvx --python 3.12 pip@26.3.1 index versions "$package" \
    --python-version "$version" --disable-pip-version-check) || {
      status=$?
      error "Package index lookup failed for $package on Python $version (exit $status). Check the pip error above."
      return 1
    }

  while IFS= read -r line; do
    [[ $line == "Available versions: "* ]] || continue
    IFS=, read -r first second third rest <<<"${line#Available versions: }"
    if [[ -n $first ]]; then
      printf '  Python %s: %s%s%s\n' "$version" "$first" "${second:+,$second}" "${third:+,$third}"
      return 0
    fi
  done <<<"$output"
  error "The package index returned no recognizable version list for $package on Python $version. Expected an Available versions line from pip."
  return 1
}

main() {
  local listing name version package mode tool_bin just_version failed=0
  local -A installed=()

  run_uv --version || {
    error "Cannot query the installed uv version with uv --version."
    return 1
  }
  if ! listing=$(run_uv pip list --python "$venv_path/bin/python" --format freeze); then
    error "uv pip list could not read installed packages from $venv_path/bin/python. Check the uv error above."
    return 1
  fi
  printf 'Installed development packages in %s\n' "${venv_path##*/}"
  while IFS='=' read -r name version; do
    [[ -n $name && $name != rust-just ]] || continue
    installed["$name"]=${version#=}
  done <<<"$listing"

  if ! tool_bin=$(get_user_tool_bin); then
    failed=1
  elif [[ -x $tool_bin/just ]]; then
    if just_version=$("$tool_bin/just" --version); then
      installed["rust-just"]="${just_version#just } (user tool)"
    else
      error "Cannot query the version of just at $tool_bin/just."
      failed=1
    fi
  fi

  for package in pytest pytest-cov rust-just ruff shfmt-py pre-commit twine setuptools; do
    printf '\n%s (installed: %s)\n' "$package" "${installed[$package]:-not installed}"
    for mode in "${TRIAGE_PYTHONS[@]}"; do
      version=$(python_version "$mode") || return 2
      available_versions "$package" "$version" || failed=1
    done
  done
  return "$failed"
}

main
