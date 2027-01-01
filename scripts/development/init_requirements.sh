#!/usr/bin/env bash

_triage_init_requirements() {
  unset -f _triage_init_requirements
  local scripts_dir uv_bin uv_dir
  scripts_dir=$(
    unset CDPATH
    cd -P -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P
  ) || {
    printf '[ERROR] Cannot locate the development scripts.\n' >&2
    return 2
  }

  # Keep the development library and the installer trap out of the caller's shell.
  uv_bin=$(
    # shellcheck source=scripts/development/lib/common.sh
    source "$scripts_dir/lib/common.sh" || exit 2
    if [[ ${BASH_SOURCE[0]} == "$0" ]]; then
      error "Run in your current Bash session: source scripts/development/init_requirements.sh"
      exit 2
    fi

    root=$(get_project_root) || exit 2
    required=$(sed -n '/^\[tool\.uv\]/,/^\[/s/^[[:space:]]*required-version[[:space:]]*=[[:space:]]*"==\([0-9.]*\)".*/\1/p' "$root/pyproject.toml")
    if [[ ! $required =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
      error "Cannot read the pinned uv version from $root/pyproject.toml."
      exit 2
    fi

    if ! rsync_path=$(type -P rsync); then
      if type -P apt-get >/dev/null; then
        package_manager=apt-get
      elif type -P dnf >/dev/null; then
        package_manager=dnf
      else
        error "rsync is missing and neither apt-get nor dnf is available. Install rsync with your system package manager and run this script again."
        exit 2
      fi

      install_command=("$package_manager")
      if ((EUID != 0)); then
        require_tools sudo || exit 2
        install_command=(sudo "$package_manager")
      fi
      if [[ $package_manager == apt-get ]] && ! "${install_command[@]}" update >&2; then
        error "Could not refresh the APT package index for rsync."
        exit 1
      fi
      if ! "${install_command[@]}" install -y rsync >&2; then
        error "Could not install rsync with $package_manager."
        exit 1
      fi
      if ! rsync_path=$(type -P rsync); then
        error "$package_manager finished, but rsync was not found on PATH."
        exit 1
      fi
    fi
    success "rsync is available at $rsync_path." >&2

    install_dir=${UV_INSTALL_DIR:-${XDG_BIN_HOME:-$HOME/.local/bin}}
    if ! uv_path=$(type -P uv); then
      if [[ -x $install_dir/uv ]]; then
        uv_path="$install_dir/uv"
      else
        require_tools curl || exit 2
        installer=$(mktemp) || {
          error "Cannot create a temporary file for the uv installer."
          exit 1
        }
        trap 'rm -f -- "$installer"' EXIT
        if ! curl --proto '=https' --tlsv1.2 --fail --silent --show-error --location \
          --output "$installer" "https://astral.sh/uv/$required/install.sh" ||
          ! UV_INSTALL_DIR="$install_dir" UV_NO_MODIFY_PATH=1 sh "$installer" >&2; then
          error "Could not install uv $required in $install_dir."
          exit 1
        fi
        uv_path="$install_dir/uv"
      fi
    fi
    if ! actual=$("$uv_path" --version) || [[ $actual != "uv $required" && $actual != "uv $required "* ]]; then
      error "Expected uv $required at $uv_path. Found: ${actual:-no executable version}. Make the pinned version available on PATH."
      exit 2
    fi
    success "uv $required is available at $uv_path." >&2

    uv_command=(env -u VIRTUAL_ENV -u UV_PROJECT_ENVIRONMENT "$uv_path")
    failed=0
    for mode in "${TRIAGE_PYTHONS[@]}"; do
      version=$(python_version "$mode") || exit 2
      if ! interpreter=$("${uv_command[@]}" python find --no-project --no-python-downloads --system "$version" 2>/dev/null); then
        if ! "${uv_command[@]}" python install --no-bin "$version" >&2 ||
          ! interpreter=$("${uv_command[@]}" python find --no-project --no-python-downloads --system "$version"); then
          error "Could not prepare Python $version with uv."
          failed=1
          continue
        fi
      fi
      success "Python $version is available at $interpreter." >&2
    done
    ((failed == 0)) || exit 1
    printf '%s\n' "$uv_path"
  ) || return $?

  uv_dir=${uv_bin%/*}
  if [[ ":$PATH:" != *":$uv_dir:"* ]]; then
    export PATH="${PATH:+$PATH:}$uv_dir"
  fi
  # shellcheck source=scripts/development/shell-integration.sh
  source "$scripts_dir/shell-integration.sh" || return 2

  (
    # shellcheck source=scripts/development/lib/common.sh
    source "$scripts_dir/lib/common.sh" || exit 2
    success "uv is available on PATH and development shell functions are loaded."
  )
}

_triage_init_requirements
