# shellcheck shell=bash

TRIAGE_PYTHONS=(310 311 312)
TRIAGE_DEFAULT_PYTHON=310
# Used by sync_vms.sh and pull_vm_exports.sh.
# shellcheck disable=SC2034
TRIAGE_VM_HOSTS=(ci-debian ci-ubuntu ci-rocky)
# shellcheck disable=SC2034
TRIAGE_VM_REPO=linux-security-triage

print_status() {
  local label=$1 color=$2
  shift 2
  if [[ -t 1 && ${TERM:-} != dumb && -z ${NO_COLOR:-} ]]; then
    printf '\033[1;%sm[%s]\033[0m %s\n' "$color" "$label" "$*"
  else
    printf '[%s] %s\n' "$label" "$*"
  fi
}

success() {
  print_status OK 32 "$@"
}

error() {
  print_status ERROR 31 "$@" >&2
}

warning() {
  print_status WARNING 33 "$@" >&2
}

interrupted() {
  warning "${0##*/} interrupted by $1."
  exit "$2"
}

require_no_args() {
  if (($#)); then
    local arguments
    printf -v arguments ' %q' "$@"
    error "${0##*/} takes no arguments (received:$arguments). Run: bash scripts/development/${0##*/}"
    return 2
  fi
}

require_tools() {
  local tool
  for tool in "$@"; do
    if ! command -v "$tool" >/dev/null || [[ $tool == */* && ! -x $tool ]]; then
      if [[ $tool == "$PWD"/.venv-*/bin/* ]]; then
        error "Required executable unavailable: $tool. Run bash scripts/development/sync.sh to restore the development tools."
      else
        error "Required command '$tool' was not found on PATH. Install it or add its directory to PATH."
      fi
      return 2
    fi
  done
}

get_project_root() (
  unset CDPATH
  local root_path="${BASH_SOURCE[0]%/*}/../../.."
  if ! cd -P -- "$root_path"; then
    error "Cannot enter the project directory resolved from ${BASH_SOURCE[0]}."
    return 2
  fi
  if [[ ! -f pyproject.toml || ! -d src/linux_security_triage ]]; then
    error "Cannot identify the project root at $PWD. Expected pyproject.toml and src/linux_security_triage/."
    return 2
  fi
  pwd -P
)

python_version() {
  local mode
  for mode in "${TRIAGE_PYTHONS[@]}"; do
    if [[ $1 == "$mode" ]]; then
      printf '%s.%s\n' "${mode:0:1}" "${mode:1}"
      return 0
    fi
  done
  local received
  printf -v received '%q' "$1"
  error "Unsupported Python version selector $received. Use 310 for Python 3.10, 311 for 3.11 or 312 for 3.12."
  return 2
}

check_venv() {
  local path=$1 version=$2 actual
  if [[ ! -f $path/pyvenv.cfg || ! -x $path/bin/python ]]; then
    error "Python $version environment is missing or incomplete at $path. Run bash scripts/development/setup.sh ${path##*.venv-} if it is missing, or inspect and repair it if it already exists."
    return 2
  fi
  if ! actual=$("$path/bin/python" --version); then
    error "Cannot determine the Python version using $path/bin/python."
    return 2
  fi
  if [[ $actual != "Python $version."* ]]; then
    error "Environment $path uses $actual. Expected Python $version."
    return 2
  fi
}

select_python_mode() {
  if (($# > 1)); then
    local arguments
    printf -v arguments ' %q' "$@"
    error "Expected at most one Python version selector (received:$arguments). Choose 310, 311 or 312."
    return 2
  fi
  local mode=${1-$TRIAGE_DEFAULT_PYTHON}
  python_version "$mode" >/dev/null || return 2
  printf '%s\n' "$mode"
}

select_venv() {
  local root=$1 mode version
  shift
  mode=$(select_python_mode "$@") || return 2
  version=$(python_version "$mode") || return 2
  check_venv "$root/.venv-$mode" "$version" || return 2
  printf '%s/.venv-%s\n' "$root" "$mode"
}

run_uv() {
  env -u VIRTUAL_ENV -u UV_PROJECT_ENVIRONMENT uv "$@"
}

sync_venv() {
  local path=$1
  shift
  env -u VIRTUAL_ENV UV_PROJECT_ENVIRONMENT="$path" \
    uv sync --locked --python "$path/bin/python" "$@"
}

sync_environments() {
  local mode version path failed=0
  require_tools uv || return 2
  version=$(python_version "$1") || return 2
  if ! run_uv lock --check --python "$version"; then
    error "uv lock --check failed in $PWD. Synchronization stopped before changing any environments."
    return 1
  fi

  for mode in "$@"; do
    version=$(python_version "$mode") || return 2
    path="$PWD/.venv-$mode"
    if [[ -L $path ]]; then
      error "Cannot synchronize $path because it is a symbolic link. Choose a local project environment."
      failed=1
      continue
    fi
    if [[ -e $path ]]; then
      if ! check_venv "$path" "$version"; then
        warning "Kept $path as is. Inspect it before recreating the environment."
        failed=1
        continue
      fi
    elif ! run_uv venv --python "$version" --prompt ".venv-$mode" "$path"; then
      error "uv venv could not create the Python $version environment at $path. Check the uv error above."
      failed=1
      continue
    fi
    if sync_venv "$path"; then
      success "Synchronized $path with Python $version"
    else
      error "uv sync --locked failed for $path (Python $version). Check the uv error above."
      failed=1
    fi
  done
  return "$failed"
}

get_user_tool_bin() {
  if ! run_uv tool dir --bin; then
    error "uv could not locate its user tool directory."
    return 1
  fi
}

install_user_tools() {
  local expected_version=1.60.0 tool_bin just_version resolved

  if ! run_uv tool install --no-python-downloads "rust-just==$expected_version"; then
    error "Could not install just $expected_version as a user tool. Check the uv error above."
    return 1
  fi

  tool_bin=$(get_user_tool_bin) || return 1
  if ! just_version=$("$tool_bin/just" --version); then
    error "Cannot run the just executable installed at $tool_bin/just."
    return 1
  fi
  if [[ $just_version != "just $expected_version" ]]; then
    error "Expected just $expected_version at $tool_bin/just, got '$just_version'. Check the rust-just installation with uv tool list."
    return 1
  fi
  success "$just_version is available at $tool_bin/just."
  if ! resolved=$(command -v just) || [[ ":$PATH:" != *":$tool_bin:"* ]]; then
    warning "Add $tool_bin to PATH with uv tool update-shell, then open a new shell to run just."
  elif [[ $resolved != "$tool_bin/just" ]]; then
    warning "PATH currently resolves just to $resolved. Use $tool_bin/just or put $tool_bin first on PATH."
  fi
}

format_shell() {
  local venv_path=$1
  require_tools "$venv_path/bin/shfmt" || return 2
  "$venv_path/bin/shfmt" -i 2 -ln bash "$2" scripts/development/
}

check_distribution() {
  local dir=$1 kind=$2
  shift 2
  if (($# == 0)); then
    error "No $kind found in $dir. Expected exactly one package."
    return 2
  fi
  if (($# != 1)); then
    error "Found $# files matching $kind in $dir. Expected exactly one package."
    return 2
  fi
  if [[ ! -f $1 || ! -s $1 || -L $1 ]]; then
    error "Invalid $kind at $1. Expected a nonempty regular file in $dir."
    return 2
  fi
}

require_distributions() (
  local dir=$1
  if [[ ! -d $dir || -L $dir ]]; then
    error "Expected a local directory at $dir. Run bash scripts/development/build.sh to build the distributions."
    return 2
  fi
  shopt -s nullglob
  local -a wheels=("$dir"/*.whl) sdists=("$dir"/*.tar.gz)
  check_distribution "$dir" 'wheel (*.whl)' "${wheels[@]}" &&
    check_distribution "$dir" 'sdist (*.tar.gz)' "${sdists[@]}"
)

create_log() (
  umask 077
  if ! mkdir -p -- "$PWD/validation"; then
    error "Cannot create the log directory $PWD/validation."
    return 1
  fi
  if ! mktemp -- "$PWD/validation/$1.XXXXXXXX.log"; then
    error "Cannot create a $1 log in $PWD/validation. Check permissions and disk space."
    return 1
  fi
)

finish_log() {
  local file=$1 status=$2
  if ((status != 0)); then
    warning "Log retained: $file"
  elif ! rm -- "$file"; then
    error "Checks finished, but the log could not be removed at $file."
    return 1
  fi
}

# Validation scripts share this workspace and retain only failed checks.
start_checks() {
  local legacy_prefix=$1
  check_log_root="$PWD/validation"
  # The lock must stay available when an empty log directory is removed.
  exec {check_log_lock}<"$PWD/scripts/development" || {
    error "Cannot open the development scripts directory to lock $check_log_root."
    return 1
  }
  if ! flock -n "$check_log_lock"; then
    error "Another validation is using $check_log_root. Wait for it to finish."
    return 1
  fi
  if [[ -L $check_log_root ]] || ! (
    umask 077
    mkdir -p -- "$check_log_root"
  ); then
    error "Cannot use the validation log directory $check_log_root."
    return 1
  fi
  if ! rm -f -- "$check_log_root"/"$legacy_prefix".????????.log; then
    error "Cannot remove legacy $legacy_prefix logs in $check_log_root."
    return 1
  fi
  check_tmp=$(mktemp -d -- "$check_log_root/.checks.XXXXXXXX") || {
    error "Cannot create temporary output in $check_log_root."
    return 1
  }
  log_python=
  passed=0
  failed=0
  skipped=0
}

reset_check_scope() {
  local scope="$check_log_root/$1"
  if [[ -L $scope ]] || ! (
    umask 077
    mkdir -p -- "$scope"
  ) ||
    ! rm -f -- "$scope"/*.log; then
    error "Cannot reset the validation logs in $scope."
    return 1
  fi
}

finish_checks() {
  local status=$1 scope dir
  if [[ -z ${check_tmp:-} ]]; then
    return 0
  fi
  if ! { rm -f -- "$check_tmp/output" "$check_tmp/diagnostic" && rmdir -- "$check_tmp"; }; then
    error "Could not remove temporary validation output in $check_tmp."
    return 1
  fi
  if ((status != 0)); then
    return 0
  fi

  for scope in "${TRIAGE_PYTHONS[@]/#/python-}" packages; do
    dir="$check_log_root/$scope"
    if [[ -d $dir && ! -L $dir ]]; then
      rmdir --ignore-fail-on-non-empty -- "$dir" || return 1
    fi
  done
  rmdir --ignore-fail-on-non-empty -- "$check_log_root" || return 1
  if [[ ! -d $check_log_root ]]; then
    success "Removed empty validation directory $check_log_root."
  fi
}

write_check_header() {
  local title=$1
  shift
  if ! {
    printf '\n--- %s ---\nCommand:' "$title"
    printf ' %q' "$@"
    printf '\n'
  } >>"$log_file"; then
    error "Cannot write the log for $title at $log_file."
    return 1
  fi
}

# Python's repr escapes embedded newlines and quotes in environment values.
# Keep the rest of the diagnostic, including the surrounding call or traceback.
redact_check_output() {
  "$log_python" -I -S - "$1" <<'PY'
import re
import sys
from pathlib import Path

output = Path(sys.argv[1]).read_bytes()
mapping = re.compile(rb"""\{(?:[^{}'"]|'(?:[^'\\]|\\.)*'|"(?:[^"\\]|\\.)*")*\}""")
env_prefix = re.compile(
    rb"""(?:\b(?:env|environ|environment)\s*[:=]\s*|\benviron\(\s*"""
    rb"""|['"](?:env|environ|environment)['"]\s*:\s*)$""",
    re.IGNORECASE,
)
common_keys = re.compile(rb"""['"](PATH|HOME|USER|SHELL|PWD|LANG)['"]\s*:""")


def redact(match):
    value = match.group()
    prefix = output[max(0, match.start() - 128):match.start()]
    if env_prefix.search(prefix) or len(set(common_keys.findall(value))) >= 3:
        return b"{[process environment omitted]}"
    return value


sys.stdout.buffer.write(mapping.sub(redact, output))
PY
}

capture_check() {
  local target="$check_log_root/$1" title=$2 status log_file="$check_tmp/output"
  shift 2
  if ! (
    umask 077
    : >"$log_file"
  ) || ! write_check_header "$title" "$@"; then
    exit 1
  fi
  if NO_COLOR=1 "$@" >>"$log_file" 2>&1; then
    return 0
  else
    status=$?
  fi
  if ! (
    umask 077
    {
      redact_check_output "$log_file" &&
        printf '\nExit code: %d\n' "$status"
    } >"$check_tmp/diagnostic"
  ) || ! mv -T -- "$check_tmp/diagnostic" "$target"; then
    error "Cannot save the diagnostic for $title at $target."
    exit 1
  fi
  return "$status"
}

run_check() {
  local log_name=$1 title=$2 status
  shift 2
  if capture_check "$log_name" "$title" "$@"; then
    ((++passed))
    success "$title"
  else
    status=$?
    ((++failed))
    error "$title failed (exit $status). See $check_log_root/$log_name."
    return 1
  fi
}

skip_check() {
  skipped=$((skipped + ${2:-1}))
  print_status SKIP 36 "$1"
}

summarize_checks() {
  local total=$((passed + failed + skipped)) summary
  summary="$1 checks planned, $((passed + failed)) ran ($passed passed, $failed failed), $skipped skipped."
  if ((total != $1)); then
    error "$summary Only $total of $1 checks were accounted for."
    return 1
  fi
  if ((failed || skipped)); then
    error "$summary"
    return 1
  fi
  success "$summary"
}
