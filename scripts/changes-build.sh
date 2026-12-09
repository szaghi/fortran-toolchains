#!/usr/bin/env bash
# Does a range of commits change what Build builds (the push paths of .github/workflows/build.yml)? Selftest's first job
# asks it on a push: such a push gets its images from Build only later, so Selftest waits for Build's completion
# (workflow_run) instead of testing the images published before, or failing on a tag Build has not pushed yet (the
# lfortran full image of 6fbd1bd, "manifest unknown").
#
#   scripts/changes-build.sh BEFORE AFTER     prints the changed paths; exit 0 if any, 1 if none, 2 on a usage error
#
# A BEFORE that is not a commit of the clone (a new branch, a force push) counts as a change: waiting for Build is
# the safe side.
set -euo pipefail
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
[ $# -eq 2 ] || { sed -n '6,9p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//' >&2; exit 2; }
before=$1 after=$2
# build.yml's push paths: the quoted entries of the flow list after `paths:` in its `push:` trigger
mapfile -t paths < <(sed -n '/^  push:/,/^  [a-z_]*:$/p' "$here/../.github/workflows/build.yml" \
                     | sed -n '/paths:/,/\]/p' | grep -o "'[^']*'" | tr -d "'")
[ "${#paths[@]}" -gt 0 ] || { echo "changes-build.sh: no push paths read from build.yml" >&2; exit 2; }
if ! git cat-file -e "$before^{commit}" 2> /dev/null; then
  echo "(no commit $before here: counted as a change)"; exit 0
fi
changed=$(git diff --name-only "$before" "$after" -- "${paths[@]/#/:(glob)}")
[ -n "$changed" ] || exit 1
printf '%s\n' "$changed"
