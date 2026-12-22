#!/usr/bin/env bash
# Check that every pin of versions.env (and of setup/linux-bare-gcc.env) can be fetched where the recipes fetch it,
# downloading nothing: a pin naming a version, an asset or a package that does not exist fails here in seconds, not in
# every image build, Selftest and Contract job at once (fpm 0.14.0, 2026-12-02: its binary is named gcc-14, not gcc-12).
#
#   scripts/check-pins.sh            one line per source: ok, or MISSING with the key and the URL; exit 1 if any is missing
#
# Run before committing a change of versions.env (scripts/wsl-versions.sh --write runs it), and as the first job of the
# Build, Contract and Selftest workflows. The URLs of the tools come from common/install-tools.sh --urls, so the two
# cannot disagree; the others mirror the Dockerfiles and setup/linux-bare.sh (keep them in step).
set -uo pipefail

root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
set -a
# shellcheck disable=SC1091
. "$root/versions.env"
# shellcheck disable=SC1091
. "$root/setup/linux-bare-gcc.env"
set +a

missing=0
report() { # report STATUS KEY WHAT
  printf '%-8s %-12s %s\n' "$1" "$2" "$3"
  [ "$1" = ok ] || missing=1
}
# a URL that answers: one byte of it (some servers refuse HEAD), redirects followed, retried
reachable() { curl -fsL --retry 3 --retry-delay 2 -r 0-0 -o /dev/null "$1"; }
url() { if reachable "$2"; then report ok "$1" "$2"; else report MISSING "$1" "$2"; fi; }

# the tools (common/install-tools.sh): every URL it would download, tool by tool
for tool in "CMAKE cmake" "NINJA ninja" "NODE node" "FPM fpm" "SHELLCHECK shellcheck" "FISH fish" "PWSH pwsh"; do
  read -r key name <<< "$tool"
  if ! tool_urls=$(bash "$root/common/install-tools.sh" --urls "$name" 2> /dev/null); then
    report MISSING "$key" "common/install-tools.sh finds no download for $name ${!key}"
    continue
  fi
  for u in $tool_urls; do url "$key" "$u"; done
done

# the sources the Dockerfiles build
url OPENMPI "https://download.open-mpi.org/release/open-mpi/v${OPENMPI%.*}/openmpi-${OPENMPI}.tar.bz2"
url HDF5_COMMIT "https://github.com/HDFGroup/hdf5/archive/$HDF5_COMMIT.tar.gz"
url AFAR "https://repo.radeon.com/rocm/misc/flang/therock-afar-$AFAR-$AFAR_BUILD.tar.bz2"
# LFortran's main commit (the image clones it; the archive answers only for a commit of the repository) and the pixi
# that builds it; LFORTRAN (its git describe) is checked by the build itself, which needs the clone
url LFORTRAN_COMMIT "https://github.com/lfortran/lfortran/archive/$LFORTRAN_COMMIT.tar.gz"
for asset in pixi-x86_64-unknown-linux-musl.tar.gz pixi-x86_64-unknown-linux-musl.tar.gz.sha256; do
  url PIXI "https://github.com/prefix-dev/pixi/releases/download/v$PIXI/$asset"
done
# GCC's source from the mirrors setup/linux-bare.sh tries, in its order: ok when one answers (the redirector sends each
# request to a random mirror, and a broken one failed every workflow's first job twice, 2026-12-08 and 2026-12-09)
gcc_src=gcc-$GCC_SOURCE_VERSION/gcc-$GCC_SOURCE_VERSION.tar.xz
gcc_ok=
for m in https://ftpmirror.gnu.org/gcc https://ftp.gnu.org/gnu/gcc https://sourceware.org/pub/gcc/releases; do
  if reachable "$m/$gcc_src"; then gcc_ok=$m/$gcc_src; break; fi
done
if [ -n "$gcc_ok" ]; then report ok GCC "$gcc_ok"; else report MISSING GCC "$gcc_src from no GNU mirror"; fi
url LINUX_BARE "https://github.com/${FORTRAN_TOOLCHAINS_REPOSITORY:-szaghi/fortran-toolchains}/releases/download/$LINUX_BARE_GCC_TAG/$LINUX_BARE_GCC_ASSET"

# the base images (Docker Hub tags)
url GCC "https://hub.docker.com/v2/repositories/library/gcc/tags/$GCC"
url UBUNTU "https://hub.docker.com/v2/repositories/library/ubuntu/tags/$UBUNTU"

# the Python packages of the images' venv (PyPI)
for pin in "FOBIS FoBiS.py" "FORD ford" "FORMAL formal-ford2vitepress" "NUMPY numpy" "H5PY h5py"; do
  read -r key package <<< "$pin"
  url "$key" "https://pypi.org/pypi/$package/${!key}/json"
done

# the SDKs, from their vendors' apt repositories (the Dockerfiles install these exact versions)
apt_has() { # apt_has KEY PACKAGES_URL PACKAGE VERSION: the package at VERSION-<build> in the repository's index
  local key=$1 index=$2 package=$3 version=$4 text
  if [[ $index == *.gz ]]; then text=$(curl -fsSL --retry 3 "$index" | gunzip 2> /dev/null); else text=$(curl -fsSL --retry 3 "$index"); fi
  if printf '%s\n' "$text" | awk -v p="$package" -v v="$version" '
      /^Package: / {name = $2} /^Version: / {if (name == p && index($2, v "-") == 1) found = 1}
      END {exit !found}'; then
    report ok "$key" "$package $version (apt)"
  else
    report MISSING "$key" "$package $version in $index"
  fi
}
nvidia=https://developer.download.nvidia.com/hpc-sdk/ubuntu/amd64/Packages
nvidia_ng=https://developer.download.nvidia.com/hpc-sdk/ngbeta/ubuntu/amd64/Packages
intel=https://apt.repos.intel.com/oneapi/dists/all/main/binary-amd64/Packages.gz
apt_has NVHPC "$nvidia" "nvhpc-${NVHPC/./-}" "$NVHPC"
apt_has NVHPC_NG "$nvidia_ng" "nvhpc-${NVHPC_NG/./-}" "$NVHPC_NG"
apt_has IFX "$intel" "intel-oneapi-compiler-fortran-${IFX%.*}" "$IFX"
apt_has INTEL_MPI "$intel" "intel-oneapi-mpi-${INTEL_MPI%.*}" "$INTEL_MPI"
apt_has INTEL_MPI "$intel" "intel-oneapi-mpi-devel-${INTEL_MPI%.*}" "$INTEL_MPI"

[ "$missing" = 0 ] && echo "every pin can be fetched" || echo "some pins cannot be fetched: fix versions.env (or the recipe) before pushing"
exit "$missing"
