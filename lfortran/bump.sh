#!/usr/bin/env bash
# Move the lfortran image to another commit of LFortran's main: LFORTRAN_COMMIT and LFORTRAN in versions.env, then
# lfortran/pixi.lock (lfortran/lock.sh) and the pins check (scripts/check-pins.sh). LFORTRAN is the commit's
# `git describe --tags` at 9 hex digits, computed on a blobless clone of the whole history as the Dockerfile computes
# it (a shallow clone or another abbreviation gives another string, and the build refuses the pin).
#
#   lfortran/bump.sh [<commit>]      default: the head of LFortran's main; refuses a commit that is not on main
#
# It builds, commits and installs nothing. Next: REGISTRY=local scripts/build.sh lfortran full (and gui), which runs
# every build-time check, then commit versions.env and lfortran/pixi.lock; WSL copies /opt/lfortran out of the image
# (the cookbook's Maintaining page).
set -euo pipefail
root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
env_file=$root/versions.env
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

git clone -q --filter=blob:none --no-checkout https://github.com/lfortran/lfortran "$tmp/lfortran"
cd "$tmp/lfortran"
commit=$(git rev-parse --verify "${1:-origin/main}^{commit}")
git merge-base --is-ancestor "$commit" origin/main \
  || { echo "bump.sh: $commit is not on LFortran's main" >&2; exit 1; }
described=$(git -c core.abbrev=9 describe --tags "$commit")
version=${described#v}
cd "$root"

old_commit=$(sed -n 's/^LFORTRAN_COMMIT=//p' "$env_file")
old_version=$(sed -n 's/^LFORTRAN=//p' "$env_file")
if [ "$commit" = "$old_commit" ]; then
  echo "bump.sh: versions.env already pins $version ($commit)"; exit 0
fi
if [ "$(grep -c '^LFORTRAN=' "$env_file")" -ne 1 ] || [ "$(grep -c '^LFORTRAN_COMMIT=' "$env_file")" -ne 1 ]; then
  echo "bump.sh: versions.env must hold exactly one LFORTRAN= and one LFORTRAN_COMMIT= line" >&2; exit 1
fi
sed -i "s/^LFORTRAN=.*/LFORTRAN=$version/; s/^LFORTRAN_COMMIT=.*/LFORTRAN_COMMIT=$commit/" "$env_file"
echo "versions.env: LFORTRAN $old_version -> $version, LFORTRAN_COMMIT $old_commit -> $commit"
old_mm=$(cut -d. -f1-2 <<< "$old_version") mm=$(cut -d. -f1-2 <<< "$version")
if [ "$old_mm" != "$mm" ]; then
  echo "note: the major.minor moves ($old_mm -> $mm): the image tag becomes lfortran-$mm"
fi

"$root/lfortran/lock.sh"
"$root/scripts/check-pins.sh"
echo "next: REGISTRY=local scripts/build.sh lfortran full --build-arg JOBS=16 (and gui); then commit versions.env and lfortran/pixi.lock"
