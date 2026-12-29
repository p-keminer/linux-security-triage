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
if ((EUID == 0)); then
  error "validate.sh requires an unprivileged Bash session. Run it as your regular user without sudo."
  exit 2
fi

# run_check invokes this function through its command argument.
# shellcheck disable=SC2317
check_ruff() {
  local ruff=$1 status
  require_tools "$ruff" || return 2
  "$ruff" check . && return 0
  status=$?
  if ((status == 1)); then
    "$ruff" check . --statistics
  fi
  return "$status"
}

modes=("${TRIAGE_PYTHONS[@]}")
if (($#)); then
  mode=$(select_python_mode "$@") || exit 2
  modes=("$mode")
fi

require_tools flock || exit 2
check_tmp=
trap 'finish_checks "$?" || exit 1' EXIT
trap 'interrupted HUP 129' HUP
trap 'interrupted INT 130' INT
trap 'interrupted TERM 143' TERM
start_checks validate || exit 1
for mode in "${modes[@]}"; do
  reset_check_scope "python-$mode" || exit 1
done
require_tools uv || exit 2

# Keep going after a failed check or an unavailable environment.
checks_per_environment=6
venv_paths=()
unavailable=()
for mode in "${modes[@]}"; do
  if venv_path=$(select_venv "$root" "$mode"); then
    venv_paths+=("$venv_path")
  else
    unavailable+=("$mode")
  fi
done
if ((${#venv_paths[@]} == 0)); then
  exit 2
fi
for mode in "${unavailable[@]}"; do
  skip_check ".venv-$mode is unavailable ($checks_per_environment checks skipped)" "$checks_per_environment"
done
for venv_path in "${venv_paths[@]}"; do
  name=${venv_path##*/}
  scope="python-${name#.venv-}"
  python="$venv_path/bin/python"
  ruff="$venv_path/bin/ruff"
  log_python=$python
  run_check "$scope/dependencies.log" "Installed dependencies in $name" run_uv pip check --python "$python"
  run_check "$scope/lockfile.log" "Development environment $name matches uv.lock" sync_venv "$venv_path" --check
  run_check "$scope/ruff-check.log" "Python lint in $name (ruff check .)" check_ruff "$ruff"
  run_check "$scope/ruff-format.log" "Python formatting in $name (ruff format --check .)" "$ruff" format --check .
  run_check "$scope/shfmt.log" "Bash formatting in $name (shfmt diff for scripts/development/)" format_shell "$venv_path" -d
  run_check "$scope/pytest.log" "Regular and unprivileged live tests in $name" "$python" -m pytest --live \
    --verbosity=-1 --tb=long --no-showlocals
done

status=0
summarize_checks "$((checks_per_environment * ${#modes[@]}))" || status=1
if ((${#unavailable[@]})); then
  exit 2
fi
exit "$status"
