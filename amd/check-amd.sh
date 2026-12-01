#!/usr/bin/env bash
# Run inside the amd image at build time (a failure fails the build): what the AFAR drop must do beyond the contract.
#
#   check-amd.sh [gpu-target]     (default gfx942, Thera's MI300X)
#
# amdflang builds and runs an OpenMP (host) program on 2 threads; it compiles an OpenMP target region for the GPU
# target and links it with the HIP runtime (-lamdhip64), as ADAM's *-omp-amd modes do. The offload program is run too:
# without a GPU the OpenMP runtime falls back to the host, so it must still print the right sum. amdclang++ builds and
# runs a C++ program (the drop's clang against the distribution's libstdc++). A static library is archived with ar
# and linked (the projects' library modes; binutils is not pulled in by anything else in this image, and Open MPI's
# configure needs its nm). FoBiS, through cpp, does not see a `use` that an #ifdef removes: a program with one of a module
# that does not exist builds (without cpp FoBiS scans the raw text and compiles what the #ifdef excludes).
set -euo pipefail
target=${1:-gfx942}
work=$(mktemp -d); cd "$work"
trap 'rm -rf "$work"' EXIT

cat > omp.f90 <<'EOF'
program omp
use omp_lib
implicit none
integer :: i, n
n = 0
!$omp parallel do reduction(+:n) num_threads(2)
do i = 1, 1000
  n = n + i
end do
if (n /= 500500) error stop 1
print '(a,i0)', 'openmp host ok, threads available: ', omp_get_max_threads()
end program omp
EOF
amdflang -O2 -fopenmp omp.f90 -o omp && ./omp

cat > offload.f90 <<'EOF'
program offload
implicit none
integer :: i
real(8) :: a(1000), s
a = 1d0
s = 0d0
!$omp target teams distribute parallel do reduction(+:s) map(to:a)
do i = 1, size(a)
  s = s + a(i)
end do
if (abs(s - 1000d0) > 0d0) error stop 1
print '(a)', 'openmp offload ok (host fallback)'
end program offload
EOF
amdflang -O2 -fopenmp --offload-arch="$target" offload.f90 -o offload -lamdhip64
echo "offload: compiled and linked for $target"
OMP_TARGET_OFFLOAD=default ./offload

printf '#include <iostream>\n#include <vector>\nint main() { std::vector<int> v{1, 2}; std::cout << "c++ ok " << v.size() << "\\n"; }\n' > p.cpp
amdclang++ p.cpp -o pcpp && ./pcpp

printf 'module m\ncontains\nsubroutine hello()\nprint "(a)", "static library ok"\nend subroutine hello\nend module m\n' > m.f90
printf 'program p\nuse m\ncall hello()\nend program p\n' > pm.f90
amdflang -c m.f90 -o m.o && ar rcs libm_check.a m.o && ranlib libm_check.a && nm libm_check.a | grep -qi hello
amdflang pm.f90 -L. -lm_check -o pm && ./pm

# guarded.F90 cannot compile (it uses a missing module); only an #ifdef-ed out `use` refers to it
mkdir fobis_cpp && cd fobis_cpp
printf 'module guarded\nuse missing_module\nend module guarded\n' > guarded.F90
printf 'program p\n#ifdef WITH_GUARDED\nuse guarded\n#endif\nimplicit none\nprint "(a)", "fobis cpp ok"\nend program p\n' > p.F90
fobis build --compiler amd --src . --target p.F90 > build.log 2>&1 || { cat build.log; exit 1; }
./p
