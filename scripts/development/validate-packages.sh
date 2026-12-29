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
if ((EUID == 0)); then
  error "validate-packages.sh requires an unprivileged Bash session. Run it as your regular user without sudo."
  exit 2
fi
require_tools flock || exit 2

exec 9<. || {
  error "Cannot open the project directory $root to acquire the distribution lock."
  exit 1
}
if ! flock -sn 9; then
  error "Cannot acquire the shared distribution lock in $root. Retry after the build finishes."
  exit 1
fi

on_exit() {
  local status=$?
  trap '' HUP INT TERM
  if [[ -n $workspace ]] && ! rm -rf -- "$workspace"; then
    error "Could not remove the temporary package test directory $workspace."
    status=1
  fi
  finish_checks "$status" || status=1
  exit "$status"
}

check_installation() {
  local artifact=$1 version=$2 blocked=$3
  local title="${artifact##*/} / Python $version"
  local prefix="packages/$artifact_type-python-${version/./}"
  local venv="$workspace/${artifact##*/}-$version"
  local python="$venv/bin/python" cli="$venv/bin/triage"
  local step

  if [[ -n $blocked ]]; then
    skip_check "$title / create virtual environment ($blocked)"
  elif ! run_check "$prefix-create-venv.log" "$title / create virtual environment" run_uv venv --python "$version" "$venv"; then
    blocked="virtual environment creation failed"
  fi

  if [[ -n $blocked ]]; then
    skip_check "$title / install package ($blocked)"
  elif ! run_check "$prefix-install.log" "$title / install package" run_uv pip install --python "$python" \
    --constraint "$workspace/constraints.txt" "$artifact"; then
    blocked="package installation failed"
  fi

  if [[ -n $blocked ]]; then
    for step in 'check installed dependencies' 'triage --help' 'linux-security-triage --help' \
      'python -m linux_security_triage --help' 'triage --config' \
      'triage --network --output raw-txt' 'triage --network --output json'; do
      skip_check "$title / $step ($blocked)"
    done
    return 0
  fi

  run_check "$prefix-dependencies.log" "$title / check installed dependencies" run_uv pip check --python "$python"
  # Keep the application's own logs inside this disposable environment.
  HOME="$venv" run_check "$prefix-triage-help.log" "$title / triage --help" "$cli" --help
  HOME="$venv" run_check "$prefix-long-help.log" "$title / linux-security-triage --help" "$venv/bin/linux-security-triage" --help
  HOME="$venv" run_check "$prefix-module-help.log" "$title / python -m linux_security_triage --help" "$python" -m linux_security_triage --help
  HOME="$venv" run_check "$prefix-config.log" "$title / triage --config" "$cli" --config
  HOME="$venv" run_check "$prefix-network-raw.log" "$title / triage --network --output raw-txt" "$cli" --network --output raw-txt
  HOME="$venv" run_check "$prefix-network-json.log" "$title / triage --network --output json" "$cli" --network --output json
}

umask 077
workspace=
check_tmp=
trap on_exit EXIT
trap 'interrupted HUP 129' HUP
trap 'interrupted INT 130' INT
trap 'interrupted TERM 143' TERM
start_checks packages || exit 1
reset_check_scope packages || exit 1

venv_path=$(select_venv "$root") || exit 2
log_python="$venv_path/bin/python"
twine="$venv_path/bin/twine"
require_tools uv "$twine" || exit 2
require_distributions "$root/dist" || exit 2
artifacts=("$root"/dist/*.whl "$root"/dist/*.tar.gz)

workspace=$(mktemp -d /tmp/triage-packages.XXXXXXXX) || {
  error "Cannot create an isolated package test directory under /tmp. Check permissions and disk space."
  exit 1
}
unset PYTHONPATH PYTHONHOME
if ! capture_check packages/constraints.log "Runtime constraints from $root/uv.lock" \
  run_uv export --python "$log_python" --locked --no-dev --no-emit-project --no-hashes \
  --no-header --output-file "$workspace/constraints.txt"; then
  error "uv export could not read runtime constraints from $root/uv.lock. See $check_log_root/packages/constraints.log."
  exit 1
fi
cd -- "$workspace" || {
  error "Cannot enter the isolated package test directory $workspace."
  exit 1
}

for artifact in "${artifacts[@]}"; do
  blocked=
  artifact_type=sdist
  if [[ $artifact == *.whl ]]; then
    artifact_type=wheel
  fi
  if ! run_check "packages/$artifact_type-twine.log" "${artifact##*/} / Twine metadata check (--strict)" "$twine" --no-color check --strict "$artifact"; then
    blocked="Twine metadata check failed"
  fi
  for mode in "${TRIAGE_PYTHONS[@]}"; do
    version=$(python_version "$mode") || exit 2
    check_installation "$artifact" "$version" "$blocked"
  done
done
summarize_checks 56
