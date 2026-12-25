BOLD='\033[1m'
GREEN='\033[32m'
RED='\033[31m'
RESET='\033[0m'

SHFMT_ARGS=(-i 2 -ln bash)

check_argument_count() {
  [ "$#" -le 1 ]
}

check_argument_count2() {
  [ "$#" -eq 2 ]
}

check_project_root() {
  [ -d "${TRIAGE_ROOT:-}" ]
}

check_venv_exists() {
  [ -f "${1:-}/bin/activate" ] &&
    [ -x "${1:-}/bin/python" ] &&
    [ -n "${1:-}" ]
}

check_active_venv() {
  [ -n "${ACTUAL_VENV:-}" ] &&
    [ "${VIRTUAL_ENV:-}" = "$ACTUAL_VENV" ] &&
    check_venv_exists "$ACTUAL_VENV"
}

check_uv_available() {
  command -v uv >/dev/null 2>&1
}

print_success() {
  printf '%s %b%s%b\n' "$1" "$BOLD$GREEN" "$2" "$RESET"
}

print_error() {
  printf '%s %b%s%b\n' "$1" "$BOLD$RED" "$2" "$RESET" >&2
}

create_python_version() {
  echo "${1:0:1}.${1:1}"
}

check_python_version() {
  if check_argument_count "$@"; then
    case "${1:-}" in
    "310" | "311" | "312")
      return 0
      ;;
    esac
  fi
  return 1
}

get_project_root() {
  local project_root

  if ! project_root=$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd -P); then
    return 1
  fi

  printf '%s\n' "$project_root"
  return 0
}

get_venv_path() {
  local project_root

  if ! check_python_version "$@"; then
    return 1
  fi

  if ! project_root=$(get_project_root); then
    return 1
  fi

  printf '%s/.venv-%s\n' "$project_root" "$1"
  return 0
}

create_venv() {
  if ! check_argument_count2 "$@"; then
    print_error "Expected two arguments, got $*" "INVALID ARGUMENTS: "
    return 1
  fi

  if ! check_venv_exists "$1"; then
    if ! uv venv --python "$2" --prompt "${1##*/}" "$1"; then
      return 2
    fi
  fi
  if ! UV_PROJECT_ENVIRONMENT="$1" uv sync --locked --python "$2"; then
    return 3
  fi

  return 0
}

setup_venv() {

  if ! check_argument_count "$@"; then
    print_error "Expected a single argument, got $*" "INVALID ARGUMENT"
    return 2
  fi

  local MODE=${1:-}
  local EXPECTED_VENV
  local VERSION

  if ! EXPECTED_VENV=$(get_venv_path "$MODE"); then
    print_error "Expected 312, 311, 310 got $1" "INVALID ARGUMENT"
    return 3
  fi

  VERSION=$(create_python_version "$MODE")
  if ! create_venv "$EXPECTED_VENV" "$VERSION"; then
    print_error "uv sync $VERSION" "FAILED"
    return 5
  fi

  print_success "$EXPECTED_VENV synced $VERSION" "SUCCESS"
  if ! "$EXPECTED_VENV/bin/pre-commit" install --install-hooks; then
    print_error "Git hook installation" "FAILED"
    return 6
  fi
  print_success "Git hook installation" "SUCCESS"
  return 0

}

check_validation_requirements() {

  if ! check_project_root; then
    print_error "Project root" "NOT AVAILABLE"
    return 2
  fi

  if ! check_active_venv; then
    print_error "Triage virtual environment" "NOT ACTIVE"
    return 3
  fi

}

check_change_to_project_root() {
  if ! PROJECT_ROOT=$(get_project_root) || ! cd "$PROJECT_ROOT"; then
    print_error "could not change diretory to $PROJECT_ROOT" "FAILED"
    return 1
  fi
  return 0
}

check_setup_requirements() {
  if ! check_uv_available; then
    print_error "uv not available" "MISSING REQUIREMENTS"
    return 1
  fi

  if ! check_change_to_project_root; then
    return 2
  fi
  return 0
}

check_full_requirements() {
  if ! check_validation_requirements; then
    print_error "validation requirements" "NOT MATCH"
    return 1
  fi

  if ! check_setup_requirements; then
    print_error "validation requirements" "NOT MATCH"
    return 2
  fi
}
