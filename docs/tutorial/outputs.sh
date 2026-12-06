#!/usr/bin/env bash
# The outputs the tutorial and the cookbook show, each produced by its command in the published image on a fresh copy
# of the Selftest fixture (tests/fixture), never typed by hand (#7 step 3.1). The pages include them
# (<<< @/tutorial/outputs/NAME.txt).
#
#   docs/tutorial/outputs.sh            run every command, write docs/tutorial/outputs/<name>.txt
#   docs/tutorial/outputs.sh --check    run them again and compare: exit 1 on any difference
#   docs/tutorial/outputs.sh NAME...    only these
#
# Each output starts with the command as typed in the page ("$ ..."). Temporary paths and timings are normalised, so
# a rerun on an image of the same pins gives the same bytes; a new pin changes the outputs (a docs change, reviewed).
# The images are the current tags of scripts/build.sh, pulled before each run (a local image under a moved tag would
# otherwise pass --check against a build CI no longer runs). No workflow runs this: rerun --check after an image
# change (docs/cookbook/maintaining.md). Needs docker and the registry.
# shellcheck disable=SC2016  # the commands expand in the container, not here
set -euo pipefail

root=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
out=$root/docs/tutorial/outputs
check=0
[ "${1:-}" = --check ] && { check=1; shift; }

img() { "$root/scripts/build.sh" "$1" "$2" --tag; }

# add NAME VENDOR FLAVOUR COMMAND [SHOWN]: COMMAND runs in /w (a copy of the fixture) with this repository read-only at
# /repo; SHOWN is what the page prints after "$ " (default: COMMAND)
names=() vendors=() flavours=() cmds=() showns=()
add() { names+=("$1"); vendors+=("$2"); flavours+=("$3"); cmds+=("$4"); showns+=("${5:-$4}"); }
add compiler gnu full 'gfortran --version | head -1'
add contract gnu full "env | grep -E '^(FC|CC|CXX|MPIFC|MPIRUN|HDF5_ROOT|TOOLCHAIN[A-Z_]*)=' | sort"
add check gnu full 'mpifort -I$HDF5_ROOT/include /opt/toolchain/check.f90 -o check -L$HDF5_ROOT/lib -lhdf5_fortran -lhdf5_f90cstub -lhdf5 -lz -ldl -lm && mpirun -np 2 ./check'
add fobis-build gnu full 'fobis build --mode tests-gnu && bash scripts/run_tests.sh && cat exe/fixture_test_sum.log'
add fpm-test gnu full 'fpm test --compiler "$FC" --c-compiler "$CC"'
add coverage gnu full 'FoBiS.py rule --ex makecoverage-analysis > /dev/null && cat docs/public/coverage.json'
add matrix-gnu gnu full 'bash scripts/ci/matrix.sh'
add matrix-lfortran lfortran lite 'bash scripts/ci/matrix.sh'
add omp-lfortran lfortran lite 'cp /repo/docs/cookbook/snippets/omp_sum.f90 . && lfortran --openmp omp_sum.f90 -o omp_sum -lgomp && OMP_NUM_THREADS=2 ./omp_sum' \
  'lfortran --openmp omp_sum.f90 -o omp_sum -lgomp && OMP_NUM_THREADS=2 ./omp_sum'
add hdf5-cmake gnu full 'cp -r /repo/docs/cookbook/snippets/hdf5-cmake h && cd h && cmake -S . -B build -G Ninja > /dev/null && cmake --build build > /dev/null && ./build/h5demo' \
  'cmake -S . -B build -G Ninja > /dev/null && cmake --build build > /dev/null && ./build/h5demo'
add hdf5-fpm gnu full 'cp -r /repo/docs/cookbook/snippets/hdf5-fpm f && cd f && fpm run --compiler "$MPIFC" --c-compiler mpicc' \
  'fpm run --compiler "$MPIFC" --c-compiler mpicc'
add hdf5-fobis gnu full 'cp -r /repo/docs/cookbook/snippets/hdf5-fobis h && cd h && fobis build > /dev/null && ./build/h5demo' \
  'fobis build > /dev/null && ./build/h5demo'
add pkg-config gnu full 'pkg-config --libs hdf5_fortran'
add notes gnu full 'python3 /repo/scripts/release-notes.py v1.2.3 CHANGELOG.md'

normalise() {
  # fpm's per-file progress lines come in the order its parallel compilation finishes them: only the last one stays
  sed -E -e '/^\[ *[0-9]+%\] +[^P ]/d' -e '/^\[ *[0-9]+%\] +[^ ]+ +done\.$/d' \
         -e 's#/tmp/[A-Za-z0-9._/-]+#/tmp/...#g' \
         -e 's/[0-9]+(\.[0-9]+)? ?(s|ms|sec|seconds)\b/T\2/g' \
         -e 's/\x1b\[[0-9;]*m//g'
}

run() {
  local name=$1 vendor=$2 flavour=$3 cmd=$4 shown=${5:-$4}
  local image
  image=$(img "$vendor" "$flavour")
  {
    printf '$ %s\n' "$shown"
    docker run --rm --pull always -q -v "$root:/repo:ro" -e HOME=/tmp "$image" \
      bash -c "cp -r /repo/tests/fixture /w && cd /w && { $cmd ; } 2>&1" | normalise
  }
}

mkdir -p "$out"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
fail=0 n=0
for i in "${!names[@]}"; do
  name=${names[$i]} vendor=${vendors[$i]} flavour=${flavours[$i]} cmd=${cmds[$i]} shown=${showns[$i]}
  if [ $# -gt 0 ] && ! printf '%s\n' "$@" | grep -qx "$name"; then continue; fi
  n=$((n + 1))
  run "$name" "$vendor" "$flavour" "$cmd" "$shown" > "$tmp/$name.txt" || { echo "outputs.sh: $name failed" >&2; cat "$tmp/$name.txt" >&2; exit 1; }
  if [ "$check" = 1 ]; then
    if diff -u "$out/$name.txt" "$tmp/$name.txt"; then echo "ok    $name"; else echo "DIFF  $name"; fail=$((fail + 1)); fi
  else
    cp "$tmp/$name.txt" "$out/$name.txt"
    echo "wrote docs/tutorial/outputs/$name.txt ($(wc -l < "$tmp/$name.txt") lines)"
  fi
done
[ "$check" = 0 ] || echo "outputs.sh: $n outputs, $fail different"
[ "$fail" = 0 ]
