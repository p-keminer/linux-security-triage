#!/usr/bin/env bash

if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then
  echo "Use source to execute this script." >&2
  exit 1
fi

source "$(dirname "${BASH_SOURCE[0]}")/lib/common.sh" || return 1

if ! check_active_venv; then
  print_error "Triage virtual environment" "NOT ACTIVE"
  return 2
fi

if ! declare -F deactivate >/dev/null; then
  print_error "deactivate" "NOT AVAILABLE"
  return 3
fi

if ! deactivate; then
  print_error "$ACTUAL_VENV" "DEACTIVATION FAILED"
  return 4
fi

print_success "$ACTUAL_VENV" "INACTIVE"

printf "\n%bREMOVED VARIABLES%b\n" "$BOLD" "$RESET"

printf "  %b%-22s%b -> %s\n" \
  "$BOLD" "TRIAGE_ROOT" "$RESET" "$TRIAGE_ROOT"

printf "  %b%-22s%b -> %s\n" \
  "$BOLD" "ACTUAL_VENV" "$RESET" "$ACTUAL_VENV"

printf "  %b%-22s%b -> %s\n" \
  "$BOLD" "UV_PROJECT_ENVIRONMENT" "$RESET" "$UV_PROJECT_ENVIRONMENT"

unset TRIAGE_ROOT ACTUAL_VENV UV_PROJECT_ENVIRONMENT
unset BOLD GREEN RED RESET
unset SHFMT_ARGS
unset PROJECT_ROOT

unset -f check_argument_count
unset -f check_project_root
unset -f check_python_version
unset -f get_project_root
unset -f get_venv_path
unset -f check_venv_exists
unset -f check_active_venv
unset -f check_uv_available
unset -f print_success
unset -f print_error
unset -f check_argument_count2
unset -f create_python_version
unset -f create_venv
unset -f setup_venv
unset -f check_validation_requirements
unset -f check_change_to_project_root
unset -f check_setup_requirements
unset -f check_full_requirements

return 0
