#!/usr/bin/env bash

script_dir=$(dirname -- "${BASH_SOURCE[0]}") || exit 2
# shellcheck source=scripts/development/lib/common.sh
source "$script_dir/lib/common.sh" || {
  printf '[ERROR] Cannot load the development library at %s.\n' "$script_dir/lib/common.sh" >&2
  exit 2
}

require_no_args "$@" || exit 2
require_tools git rsync ssh || exit 2
root=$(get_project_root) || exit 2

file_list=$(mktemp) || {
  error "Cannot create a temporary file list for rsync."
  exit 1
}
trap 'rm -f -- "$file_list"' EXIT
trap 'interrupted HUP 129' HUP
trap 'interrupted INT 130' INT
trap 'interrupted TERM 143' TERM

# Include tracked files and untracked files that Git does not ignore.
if ! (
  set -o pipefail
  git -C "$root" ls-files --cached --others --exclude-standard --deduplicate -z |
    while IFS= read -r -d '' path; do
      if [[ -f $root/$path || -L $root/$path ]]; then
        printf '%s\0' "$path" || exit 1
      fi
    done
) >"$file_list"; then
  error "Could not read the file list from Git in $root."
  exit 1
fi

# Reconcile only files previously sent by this script and still unchanged on the VM.
reconcile=$(cat <<'REMOTE'
set -euo pipefail
umask 077
if [[ -L $1 ]]; then
  printf '[ERROR] Refusing to reconcile a symlinked project directory.\n' >&2
  exit 1
fi
cd -- "$1"
manifest=.triage-sync-files
if [[ -L $manifest || ( -e $manifest && ! -f $manifest ) ]]; then
  printf '[ERROR] Invalid VM sync manifest.\n' >&2
  exit 1
fi
next=$(mktemp .triage-sync-files.XXXXXXXX)
trap 'rm -f -- "$next"' EXIT

fingerprint() {
  local path=$1 parent=$1
  case "/$path/" in
    //* | */../* | */./* | */.git/* | /.triage-sync-files* | /exports/* | /reports/* | /logs/* | */.venv/* | */.venv-*/* | */venv/* | */venv-*/* | */env/* | */env-*/*)
      return 1 ;;
  esac
  [[ $path != *.log ]] || return 1
  while [[ $parent == */* ]]; do
    parent=${parent%/*}
    [[ ! -L $parent ]] || return 1
  done
  if [[ -L $path ]]; then
    printf 'link:'
    readlink -z -- "$path" | sha256sum
  elif [[ -f $path ]]; then
    printf 'file:'
    sha256sum < "$path"
  else
    return 1
  fi
}

declare -A current=()
while IFS= read -r -d '' path; do
  current["$path"]=1
  if signature=$(fingerprint "$path"); then
    printf '%s\0%s\0' "$path" "$signature" >>"$next"
  fi
done

if [[ -f $manifest ]]; then
  while IFS= read -r -d '' path && IFS= read -r -d '' previous; do
    [[ -n $path && -z ${current[$path]+present} ]] || continue
    if signature=$(fingerprint "$path") && [[ $signature == "$previous" ]]; then
      rm -- "$path"
    fi
  done <"$manifest"
fi
mv -fT -- "$next" "$manifest"
REMOTE
)
# Quote the script for the remote login shell before executing it with Bash.
single_quote="'"
escaped_quote="'\\''"
reconcile=${reconcile//"$single_quote"/"$escaped_quote"}

remote_command="bash -c '$reconcile' -- '$TRIAGE_VM_REPO'"

failed=0
for host in "${TRIAGE_VM_HOSTS[@]}"; do
  destination="ci@$host:$TRIAGE_VM_REPO/"
  print_status SYNC 36 "Transferring project files to $destination."
  # shellcheck disable=SC2029 # The script and repository name are quoted locally.
  if rsync --archive --no-owner --no-group --rsh=ssh --from0 \
    --rsync-path="test ! -L '$TRIAGE_VM_REPO' && exec rsync" \
    --files-from="$file_list" -- "$root/" "$destination" &&
    ssh "ci@$host" "$remote_command" <"$file_list"; then
    success "Project files synchronized to $destination."
  else
    status=$?
    error "Synchronization to $destination failed (exit $status)."
    failed=1
  fi
done

exit "$failed"
