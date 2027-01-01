#!/usr/bin/env bash

script_dir=$(dirname -- "${BASH_SOURCE[0]}") || exit 2
# shellcheck source=scripts/development/lib/common.sh
source "$script_dir/lib/common.sh" || {
  printf '[ERROR] Cannot load the development library at %s.\n' "$script_dir/lib/common.sh" >&2
  exit 2
}

get_remote_reports_dir() {
  ssh -T -o ConnectTimeout=5 "$1" \
    'IFS= read -r default_reports && IFS= read -r repo_dir && export default_reports repo_dir && exec sh -s' < <(
      printf '%s\n' "$2" "$TRIAGE_VM_REPO"
      cat <<'REMOTE'
PATH="$HOME/.local/bin:$PATH"
export PATH
cli=$(command -v triage || :)
if [ -z "$cli" ]; then
  for candidate in "$HOME/$repo_dir"/.venv-*/bin/triage; do
    if [ -x "$candidate" ]; then
      cli=$candidate
      break
    fi
  done
fi

if [ -n "$cli" ]; then
  config=$("$cli" --config) || exit 1
  reports=$(printf '%s\n' "$config" | sed -n 's/^[[:blank:]]*reports[[:blank:]]*:[[:blank:]]*//p')
else
  reports=$default_reports
  config="$HOME/$repo_dir/src/linux_security_triage/config.toml"
  if [ -r "$config" ]; then
    reports=$(sed -n '/^\[paths\]/,/^\[/s/^[[:space:]]*reports[[:space:]]*=[[:space:]]*"\([^"]*\)".*/\1/p' "$config")
  fi
  case $reports in
    '~') reports=$HOME ;;
    '~/'*) reports="$HOME/${reports#'~/'}" ;;
  esac
fi

case $reports in
  /*) ;;
  *) printf 'Cannot resolve the configured reports directory.\n' >&2; exit 1 ;;
esac
if [ -d "$reports" ]; then
  printf '%s\n' "$reports"
elif [ -e "$reports" ]; then
  printf 'The configured reports path is not a directory.\n' >&2
  exit 1
fi
REMOTE
    )
}

if (($# > 1)); then
  error "Expected at most one VM selector. Choose debian, ubuntu or rocky."
  exit 2
fi

hosts=("${TRIAGE_VM_HOSTS[@]}")
if (($#)); then
  selector=${1#ci@}
  selector=${selector#ci-}
  hosts=()
  for host in "${TRIAGE_VM_HOSTS[@]}"; do
    if [[ $host == "ci-$selector" ]]; then
      hosts+=("$host")
    fi
  done
  if ((${#hosts[@]} == 0)); then
    error "Unknown VM selector '$1'. Choose debian, ubuntu or rocky."
    exit 2
  fi
fi

require_tools rsync ssh || exit 2
root=$(get_project_root) || exit 2
version=$(sed -n '/^\[project\]/,/^\[/s/^[[:space:]]*version[[:space:]]*=[[:space:]]*"\([^"]*\)".*/\1/p' "$root/pyproject.toml")
default_reports=$(sed -n '/^\[paths\]/,/^\[/s/^[[:space:]]*reports[[:space:]]*=[[:space:]]*"\([^"]*\)".*/\1/p' "$root/src/linux_security_triage/config.toml")

if [[ ! $version =~ ^[0-9][A-Za-z0-9._+!-]*$ ]]; then
  error "Cannot determine the project version from $root/pyproject.toml."
  exit 2
fi
if [[ -z $default_reports || $default_reports == *$'\n'* ]]; then
  error "Cannot determine the default reports directory from the package config.toml."
  exit 2
fi

export_dir="$root/exports/export-$version"
if [[ -L $root/exports || -L $export_dir ]]; then
  error "Cannot store reports in $export_dir because the export path contains a symbolic link."
  exit 2
fi

umask 077
if ! mkdir -p -- "$export_dir"; then
  error "Cannot create the export directory at $export_dir."
  exit 1
fi

trap 'interrupted HUP 129' HUP
trap 'interrupted INT 130' INT
trap 'interrupted TERM 143' TERM

failed=0
for host in "${hosts[@]}"; do
  target="ci@$host"
  print_status SYNC 36 "Looking for exported reports on $target."
  if reports_dir=$(get_remote_reports_dir "$target" "$default_reports"); then
    if [[ -z $reports_dir ]]; then
      print_status SKIP 33 "The configured reports directory does not exist on $target."
      continue
    fi
  else
    status=$?
    error "Cannot read the configured reports directory on $target (exit $status)."
    failed=1
    continue
  fi
  if [[ $reports_dir != /* || $reports_dir == *$'\n'* ]]; then
    error "Expected a single absolute reports directory from $target."
    failed=1
    continue
  fi

  local_dir="$export_dir/$host"
  if [[ -L $local_dir ]] || ! mkdir -p -- "$local_dir"; then
    error "Cannot use the local export directory at $local_dir."
    failed=1
    continue
  fi
  if rsync -rtps --chmod=D700,F600 --prune-empty-dirs --rsh='ssh -o ConnectTimeout=5' \
    --include='*/' --include='*.json' --include='*.txt' --exclude='*' \
    -- "$target:${reports_dir%/}/" "$local_dir/"; then
    success "Reports from $target synchronized to $local_dir."
  else
    status=$?
    error "rsync from $target failed (exit $status)."
    failed=1
  fi
done

exit "$failed"
