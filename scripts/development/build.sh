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
require_tools uv flock || exit 2

# Keep the backup path exclusive until the new directory is in place.
exec 9<. || {
  error "Cannot open the project directory $root to acquire the distribution lock."
  exit 1
}
if ! flock -n 9; then
  error "Cannot acquire the distribution lock in $root. Retry after the other build or package check finishes."
  exit 1
fi

dist="$root/dist"
backup="$root/dist-tmp"
if [[ -e $backup || -L $backup ]]; then
  error "Previous build backup already exists at $backup. Inspect and move or restore it before building again."
  exit 2
fi
if [[ -L $dist || (-e $dist && ! -d $dist) ]]; then
  error "Cannot publish the build at $dist. Expected a local directory or an unused path."
  exit 2
fi

on_exit() {
  local status=$?
  trap '' HUP INT TERM
  if [[ -d $backup && ! -e $dist && ! -L $dist ]]; then
    if mv -T -- "$backup" "$dist" >>"$log_file" 2>&1; then
      success "Restored the previous packages to $dist."
    else
      error "Could not restore $dist. The previous packages remain in $backup."
      status=1
    fi
  fi
  if [[ -n $staging ]] && ! rm -rf -- "$staging"; then
    error "Could not remove the temporary build directory $staging."
    status=1
  fi
  finish_log "$log_file" "$status" || status=1
  exit "$status"
}

build_step() {
  local title=$1 status
  shift
  write_check_header "$title" "$@" || exit 1
  if NO_COLOR=1 "$@" >>"$log_file" 2>&1; then
    success "$title"
  else
    status=$?
    error "$title failed (exit $status). See $log_file."
    exit 1
  fi
}

staging=
log_file=$(create_log build) || exit 1
trap on_exit EXIT
trap 'interrupted HUP 129' HUP
trap 'interrupted INT 130' INT
trap 'interrupted TERM 143' TERM

staging=$(mktemp -d -- "$root/.build-XXXXXXXX") || {
  error "Cannot create a temporary build directory under $root. Check permissions and disk space."
  exit 1
}
build_step "Build lockfile check ($root/uv.lock)" run_uv lock --check --python 3.12
build_step "Wheel and sdist build with Python 3.12" run_uv build --python 3.12 --out-dir "$staging"
build_step "Package file check in $staging" require_distributions "$staging"

if [[ -d $dist ]]; then
  build_step "Backup of $dist to $backup" mv -T -- "$dist" "$backup"
fi
build_step "Local build publication to $dist" mv -T -- "$staging" "$dist"
staging=

if [[ -d $backup ]]; then
  # Only discard a directory containing previous build output.
  shopt -s dotglob nullglob
  for entry in "$backup"/*; do
    if [[ -f $entry && ! -L $entry ]]; then
      case ${entry##*/} in
      linux_security_triage-*.whl | linux_security_triage-*.tar.gz) continue ;;
      .gitignore) [[ $(<"$entry") == '*' ]] && continue ;;
      esac
    fi
    warning "Backup retained at $backup because it contains ${entry##*/}. Inspect it before the next build."
    exit 0
  done
  build_step "Cleanup of the previous build at $backup" rm -rf -- "$backup"
fi
