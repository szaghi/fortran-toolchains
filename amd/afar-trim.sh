#!/usr/bin/env bash
# Extract from an AFAR drop (a whole TheRock ROCm, every GPU target) what the amd image keeps, then trim it:
#
#   afar-trim.sh <therock-afar-...tar.bz2> <prefix>
#
# Kept: the LLVM toolchain (lib/llvm: amdflang, amdclang, lld, the flang runtime and intrinsic modules, the OpenMP host
# and offload runtimes, the device libraries of every target), the drop's private system libraries (lib/rocm_sysdeps,
# which the compiler links through its RUNPATH), and the HIP/HSA runtime that OpenMP offload code links (-lamdhip64)
# with its headers (and librocm_kpack, which libamdhip64 needs since 24.x). Removed: the rest of ROCm (math and AI libraries, profilers, tests, benchmarks, documentation)
# and, inside lib/llvm, what only builds the compiler itself: the static clang/LLVM/MLIR/flang-frontend libraries,
# their headers and CMake packages. The layout below <prefix> is the drop's, so its relative RUNPATHs still resolve.
set -euo pipefail
tarball=${1:?usage: afar-trim.sh <drop.tar.bz2> <prefix>}
prefix=${2:?usage: afar-trim.sh <drop.tar.bz2> <prefix>}
top=$(basename "$tarball" .tar.bz2)

mkdir -p "$prefix"
tar -I lbzip2 -xf "$tarball" -C "$prefix" --strip-components=1 --wildcards \
    "$top/.info" "$top/llvm" "$top/amdgcn" "$top/lib/llvm" "$top/lib/rocm_sysdeps" \
    "$top/lib/libamdhip64.so*" "$top/lib/libhsa-runtime64.so*" "$top/lib/librocprofiler-register.so*" \
    "$top/lib/libamd_comgr*.so*" "$top/lib/librocm_kpack.so*" "$top/include/hip" "$top/include/hsa"
du -sh "$prefix"

llvm=$prefix/lib/llvm
# the compiler's own static libraries; the runtimes a program links stay (libc++abi, libunwind, libomp*, archer, hipfort)
find "$llvm/lib" -maxdepth 1 -name 'lib*.a' \
     ! -name 'libc++*' ! -name 'libunwind*' ! -name 'libomp*' ! -name 'libarcher*' ! -name 'libhipfort*' -delete
rm -rf "$llvm/lib/cmake" "$llvm/include/llvm" "$llvm/include/llvm-c" "$llvm/include/clang" "$llvm/include/clang-c" \
       "$llvm/include/clang-tidy" "$llvm/include/mlir" "$llvm/include/mlir-c" "$llvm/include/lld"
du -sh "$prefix"

# what a compile needs is still there
test -x "$llvm/bin/amdflang" && test -x "$llvm/bin/amdclang" && test -x "$llvm/bin/amdclang++"
test -f "$llvm/include/flang/omp_lib.mod" && test -f "$llvm/include/flang/iso_fortran_env.mod"
ls "$llvm"/lib/clang/*/lib/x86_64-unknown-linux-gnu/libflang_rt.runtime.a
test -e "$prefix/lib/libamdhip64.so"
