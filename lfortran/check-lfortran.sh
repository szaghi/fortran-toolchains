#!/usr/bin/env bash
# The lfortran image's own checks, at build time (a failure fails the build): what the projects' builds
# ask of LFortran with Ubuntu's gcc as its linker (LFORTRAN_LINKER=gcc, D4 of #5). Each program runs and its output is
# compared.
#   - a module written to a directory (-J) and used from there (-I)
#   - a .F90 preprocessed (--cpp, -D): FoBiS passes --cpp in cflags, LFortran does not preprocess by default
#   - a bind(C) call into a C function compiled by gcc ($CC)
#   - an OpenMP loop that runs on 2 threads (the team size read inside the loop: 1 when the directives are not compiled):
#     LFortran's code calls the GOMP ABI and, since 0.71, lfortran --openmp links LLVM's libomp (-lomp), which provides
#     it; the program must load the libomp the image ships in /opt/lfortran/lib, no other runtime; and the same loop
#     without the optional !$omp end parallel do, followed by a statement (LFortran 0.69.0 dropped the loop and
#     everything after it, printing nothing with exit 0: lfortran#15899)
#   - a link against an Ubuntu library (-lz from zlib1g-dev)
# With --mpi (the full flavour), the MPI that LFortran built (#5 D7), through mpif.h and use mpi, on 2 ranks, with
# the bare wrapper (it adds --implicit-interface: the choice-buffer routines have no interface): MPI_Allreduce of integer
# and real(8) scalars and arrays, LOGICAL, MPI_Recv with its status, and the sentinels MPI_IN_PLACE and
# MPI_STATUS_IGNORE, which Open MPI recognises only through lfortran/ompi-sentinels.sh (lfortran/lfortran#18537).
#
#   check-lfortran.sh [--mpi]
set -euo pipefail
mpi=${1:-}
work=$(mktemp -d); cd "$work"
trap 'rm -rf "$work"' EXIT
fail=0
check() { # check <what> <expected output> <command...>: run, compare
  local what=$1 want=$2 got; shift 2
  if got=$("$@" 2>&1) && [ "$(printf '%s' "$got" | tr -s ' ' | sed 's/^ //')" = "$want" ]; then
    printf 'ok    %s\n' "$what"
  else
    printf 'FAIL  %s: wanted "%s", got:\n%s\n' "$what" "$want" "$got"; fail=1
  fi
}

mkdir mods
cat > m.f90 <<'F'
module m
implicit none
contains
  pure integer function twice(i)
    integer, intent(in) :: i
    twice = 2*i
  end function twice
end module m
F
cat > p.F90 <<'F'
program p
use m, only: twice
implicit none
#ifdef CHECK_CPP
print '(i0)', twice(21)
#else
print '(a)', 'not preprocessed'
#endif
end program p
F
cat > c.c <<'F'
int c_add(int a, int b) { return a + b; }
F
cat > b.f90 <<'F'
program b
use iso_c_binding, only: c_int
implicit none
interface
  integer(c_int) function c_add(a, b) bind(c)
    import :: c_int
    integer(c_int), value :: a, b
  end function c_add
end interface
print '(i0)', c_add(40_c_int, 2_c_int)
end program b
F
cat > o.f90 <<'F'
program o
use omp_lib
implicit none
integer :: i, s, n
s = 0
n = 0
!$omp parallel do reduction(+:s) reduction(max:n)
do i = 1, 100
  s = s + i
  n = max(n, omp_get_num_threads())
end do
!$omp end parallel do
print '(i0,1x,i0)', s, n
end program o
F
# o.f90 without the end directive (the loop ends the construct), and a statement after it that must run
sed '/end parallel do/d; s/^end program o$/print "(a)", "after"\nend program o/' o.f90 > oe.f90
printf 'program z\nprint "(a)", "linked"\nend program z\n' > z.f90

lfortran -c -J mods m.f90 -o m.o && lfortran --cpp -DCHECK_CPP -c -I mods p.F90 -o p.o && lfortran p.o m.o -o p
check "module via -J/-I, .F90 via --cpp -D" 42 ./p
"${CC:-gcc}" -c c.c -o c.o && lfortran b.f90 c.o -o b
check "bind(C) call into gcc's C" 42 ./b
lfortran --openmp o.f90 -o o
check "OpenMP loop on 2 threads (libomp)" "5050 2" env OMP_NUM_THREADS=2 ./o
check "OpenMP runtime: the image's libomp, no libgomp" /opt/lfortran/lib/libomp.so \
  bash -c "ldd ./o | grep -E 'lib(g?omp)' | awk '{ print \$3 }' | xargs -r readlink -f | sed 's/\.so\..*/.so/' | sort -u"
lfortran --openmp oe.f90 -o oe
check "OpenMP loop without the optional end directive" "5050 2
after" env OMP_NUM_THREADS=2 ./oe
lfortran z.f90 -o z -lz
check "link against an Ubuntu library (-lz)" linked ./z

if [ "$mpi" = --mpi ]; then
  cat > mpi.inc <<'F'
  integer :: ierr, rank, s, ia(3), ir(3), st(MPI_STATUS_SIZE), cnt
  real(8) :: d, da(2), dr(2)
  logical :: lflag, lres
  call MPI_Init(ierr)
  call MPI_Comm_rank(MPI_COMM_WORLD, rank, ierr)
  call MPI_Allreduce(rank+1, s, 1, MPI_INTEGER, MPI_SUM, MPI_COMM_WORLD, ierr)
  if (rank == 0) print '(a,1x,i0)', 'sum', s
  ia = [1, 2, 3] * (rank+1)
  call MPI_Allreduce(ia, ir, 3, MPI_INTEGER, MPI_SUM, MPI_COMM_WORLD, ierr)
  if (rank == 0) print '(a,3(1x,i0))', 'array', ir
  d = 0.5d0 * (rank+1)
  call MPI_Allreduce(d, dr(1), 1, MPI_DOUBLE_PRECISION, MPI_SUM, MPI_COMM_WORLD, ierr)
  if (rank == 0) print '(a,1x,f4.2)', 'real8', dr(1)
  da = [1.25d0, -2d0] * (rank+1)
  call MPI_Allreduce(da, dr, 2, MPI_DOUBLE_PRECISION, MPI_MAX, MPI_COMM_WORLD, ierr)
  if (rank == 0) print '(a,2(1x,f5.2))', 'max', dr
  ia = [1, 2, 3] * (rank+1)
  call MPI_Allreduce(MPI_IN_PLACE, ia, 3, MPI_INTEGER, MPI_SUM, MPI_COMM_WORLD, ierr)
  if (rank == 0) print '(a,3(1x,i0))', 'in_place', ia
  lflag = (rank == 1)
  call MPI_Allreduce(lflag, lres, 1, MPI_LOGICAL, MPI_LOR, MPI_COMM_WORLD, ierr)
  if (rank == 0) print '(a,1x,l1)', 'lor', lres
  if (rank == 0) then
    call MPI_Recv(ir, 3, MPI_INTEGER, 1, 7, MPI_COMM_WORLD, st, ierr)
    call MPI_Get_count(st, MPI_INTEGER, cnt, ierr)
    print '(a,6(1x,i0))', 'recv', ir, st(MPI_SOURCE), st(MPI_TAG), cnt
    call MPI_Recv(ir, 3, MPI_INTEGER, 1, 8, MPI_COMM_WORLD, MPI_STATUS_IGNORE, ierr)
    print '(a,4(1x,i0))', 'status_ignore', ir, ierr
  else
    call MPI_Send([7, 8, 9], 3, MPI_INTEGER, 0, 7, MPI_COMM_WORLD, ierr)
    call MPI_Send([4, 5, 6], 3, MPI_INTEGER, 0, 8, MPI_COMM_WORLD, ierr)
  end if
  call MPI_Finalize(ierr)
F
  printf 'program mh\nimplicit none\ninclude "mpif.h"\ninclude "mpi.inc"\nend program mh\n' > mh.f90
  printf 'program um\nuse mpi\nimplicit none\ninclude "mpi.inc"\nend program um\n' > um.f90
  want='sum 3
array 3 6 9
real8 1.50
max 2.50 -2.00
in_place 3 6 9
lor T
recv 7 8 9 1 7 3
status_ignore 4 5 6 0'
  for binding in "mh mpif.h" "um use mpi"; do
    read -r exe what <<< "$binding"
    if "${MPIFC:-mpifort}" "$exe.f90" -o "$exe"; then
      check "MPI through $what, sentinels included (2 ranks)" "$want" "${MPIRUN:-mpirun}" -np 2 "./$exe"
    else
      printf 'FAIL  %s: %s does not compile it\n' "MPI through $what" "${MPIFC:-mpifort}"; fail=1
    fi
  done
fi
exit "$fail"
