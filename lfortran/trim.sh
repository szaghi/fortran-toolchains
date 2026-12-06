#!/usr/bin/env bash
# Trim a conda environment holding conda-forge's lfortran to what the compiler needs once Ubuntu's gcc links (D4 of
# #5): bin/lfortran, its runtime and intrinsic modules (share/lfortran), ISO_Fortran_binding.h (include/lfortran) and
# the shared libraries of the env that lfortran and its runtime load (their ldd closure). The rest is the clang/LLVM 23
# toolchain the package depends on (lfortran links LLVM statically and never calls it with LFORTRAN_LINKER=gcc), its
# sysroot, compiler-rt, the OpenMP runtimes (LFortran's OpenMP code calls the GOMP ABI: Ubuntu's libgomp, -lgomp) and
# headers: about 1 GB of 1.4.
#
#   trim.sh <env prefix>      e.g. trim.sh /opt/lfortran; prints the sizes before and after
set -euo pipefail
env=${1:?usage: trim.sh <env prefix>}
cd "$env"
echo "lfortran env before the trim: $(du -sh . | cut -f1)"

# the env's libraries lfortran and its runtime load, by real path (ldd prints them through their RUNPATHs,
# $ORIGIN/../lib), and every name (symlink) that points at one
needed=$(ldd bin/lfortran share/lfortran/lib/liblfortran_runtime.so.0 | awk '$3 ~ /^\// {print $3}' | xargs -r realpath \
         | grep "^$env/lib/" | sort -u || true)
[ -n "$needed" ] || { echo "trim.sh: ldd found no library of $env/lib: refusing to trim" >&2; exit 1; }
keep=$(mktemp)
printf '%s\n' "$needed" > "$keep"
for f in lib/*; do
  [ -d "$f" ] && ! [ -L "$f" ] && { rm -rf "$f"; continue; }
  grep -qxF "$(realpath "$f")" "$keep" || rm -f "$f"
done
rm -f "$keep"

find bin -mindepth 1 ! -name lfortran -delete
find include -mindepth 1 -maxdepth 1 ! -name lfortran -exec rm -rf {} +
find share -mindepth 1 -maxdepth 1 ! -name lfortran -exec rm -rf {} +
rm -rf x86_64-conda-linux-gnu libexec sbin ssl etc man conda-meta

# what is left must still load. Outputs are captured before they are searched: under pipefail, a reader that stops
# early (grep -q, head) kills the writer with SIGPIPE and fails the pipeline at random (Build, 2026-12-06: 14 of 200
# runs of `lfortran --version | head -1`), and a missing library would then pass the check below
libs=$(ldd bin/lfortran share/lfortran/lib/liblfortran_runtime.so.0)
if grep 'not found' <<< "$libs" >&2; then
  echo "trim.sh: a library lfortran needs is gone" >&2; exit 1
fi
version=$(bin/lfortran --version)
echo "${version%%$'\n'*}"
echo "lfortran env after the trim: $(du -sh . | cut -f1)"
