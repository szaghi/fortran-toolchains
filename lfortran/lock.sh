#!/usr/bin/env bash
# Write lfortran/pixi.lock: the pixi lockfile of LFortran's pixi.toml at LFORTRAN_COMMIT, solved by pixi PIXI (both from
# versions.env) in a fresh ubuntu:UBUNTU. LFortran ships no lockfile, so without one `pixi install` solves every
# environment of the workspace on every build, the emscripten-forge channel included, which rate-limits GitHub's
# runners (HTTP 429, Build 2026-12-08); and the build environment would float with conda-forge. The Dockerfile
# installs from this file with --locked (refused when it no longer satisfies the commit's pixi.toml): rerun this script
# whenever LFORTRAN_COMMIT or PIXI changes.
#
#   lfortran/lock.sh      needs docker and network; rewrites lfortran/pixi.lock
set -euo pipefail
root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
# shellcheck source=/dev/null
. "$root/versions.env"
: "${LFORTRAN_COMMIT:?}" "${PIXI:?}" "${UBUNTU:?}"
docker run --rm -i -e "LFORTRAN_COMMIT=$LFORTRAN_COMMIT" -e "PIXI=$PIXI" -v "$root/lfortran:/out" "ubuntu:$UBUNTU" bash -s <<'EOF'
set -euo pipefail
apt-get update -qq >/dev/null && apt-get install -y -qq --no-install-recommends ca-certificates curl >/dev/null
cd /tmp
asset=pixi-x86_64-unknown-linux-musl.tar.gz
base=https://github.com/prefix-dev/pixi/releases/download/v$PIXI
curl -fsSL --retry 5 --retry-all-errors --retry-delay 3 -o "$asset" "$base/$asset"
curl -fsSL --retry 5 --retry-all-errors --retry-delay 3 -o "$asset.sha256" "$base/$asset.sha256"
echo "$(cut -c1-64 "$asset.sha256")  $asset" | sha256sum -c >/dev/null
tar -xzf "$asset" -C /usr/local/bin pixi
mkdir w && cd w
curl -fsSL --retry 5 --retry-all-errors --retry-delay 3 -o pixi.toml \
     "https://raw.githubusercontent.com/lfortran/lfortran/$LFORTRAN_COMMIT/pixi.toml"
pixi lock
cp pixi.lock /out/pixi.lock
chown "$(stat -c %u:%g /out)" /out/pixi.lock
EOF
echo "lfortran/pixi.lock: LFortran $LFORTRAN_COMMIT, pixi $PIXI ($(wc -c < "$root/lfortran/pixi.lock") bytes)"
