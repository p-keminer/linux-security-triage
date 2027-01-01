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

failed=0
for host in "${TRIAGE_VM_HOSTS[@]}"; do
  destination="ci@$host:$TRIAGE_VM_REPO/"
  print_status SYNC 36 "Transferring project files to $destination."
  if rsync --archive --no-owner --no-group --rsh=ssh --from0 \
    --files-from="$file_list" -- "$root/" "$destination"; then
    success "Project files synchronized to $destination."
  else
    status=$?
    error "rsync to $destination failed (exit $status)."
    failed=1
  fi
done

exit "$failed"
