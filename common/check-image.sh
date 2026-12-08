#!/usr/bin/env bash
# Run inside an image at build time (a failure fails the build, so a broken image is never pushed):
#
#   check-image.sh lite                git works on a repository owned by another user (a job container's checkout)
#   check-image.sh full <mpifort> [--no-mpi-f08]
#                                      check.f90 built by <mpifort> against /opt/hdf5 and run on 2 ranks (the mpi and
#                                      hdf5 modules readable, a parallel HDF5 file written collectively and read back,
#                                      the deflate filter); an MPI_Allreduce through mpi_f08 on 2 ranks, unless the
#                                      image has no mpi_f08 (--no-mpi-f08: the lfortran image, #5 D7); a program linked
#                                      against LZ4 and LZMA
#   check-image.sh gui                 an X server under Xvfb (24-bit) whose OpenGL is Mesa's llvmpipe
set -euo pipefail
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
work=$(mktemp -d); cd "$work"
trap 'rm -rf "$work"' EXIT

case ${1:?usage: check-image.sh lite|full <mpifort>|gui} in
  lite)
    git init -q repo && chown -R 1001:1001 repo && git -C repo ls-files
    ;;
  full)
    fc=${2:?usage: check-image.sh full <mpifort>}
    "$fc" -I/opt/hdf5/include "$here/check.f90" -o check \
          -L/opt/hdf5/lib -lhdf5_fortran -lhdf5_f90cstub -lhdf5 -lz -ldl -lm
    mpirun -np 2 ./check
    # the same program linked from the pkg-config files alone, without --static (as fpm's hdf5 metapackage does)
    # shellcheck disable=SC2046 # word lists of flags
    "$fc" $(pkg-config --cflags hdf5_fortran) "$here/check.f90" -o check-pc $(pkg-config --libs hdf5_fortran)
    mpirun -np 2 ./check-pc
    # mpi_f08, where the image has it: check.f90 uses `use mpi`, the binding every image has (#5 D8)
    if [ "${3:-}" != --no-mpi-f08 ]; then
      printf '%s\n' 'program f08' 'use mpi_f08' 'implicit none' 'integer :: rank, s' 'call MPI_Init()' \
             'call MPI_Comm_rank(MPI_COMM_WORLD, rank)' \
             'call MPI_Allreduce(rank + 1, s, 1, MPI_INTEGER, MPI_SUM, MPI_COMM_WORLD)' \
             'if (rank == 0) print "(a,i0)", "mpi_f08 allreduce: ", s' 'call MPI_Finalize()' 'end program f08' > f08.f90
      "$fc" f08.f90 -o f08
      out=$(mpirun -np 2 ./f08)
      echo "$out"
      # the result line, not the whole output: HPC-X's UCX prints its warnings on stdout
      grep -qx 'mpi_f08 allreduce: 3' <<< "$out" \
        || { echo "check-image.sh: mpi_f08 MPI_Allreduce over 2 ranks is not 3" >&2; exit 1; }
    fi
    printf 'program p\nend program p\n' > lz.f90 && "$fc" lz.f90 -o lz -llz4 -llzma && ./lz
    ;;
  gui)
    xvfb-run -a -s "-screen 0 1280x1024x24" glxinfo -B > glx.txt
    grep -E 'OpenGL renderer|OpenGL core profile version' glx.txt
    grep -q llvmpipe glx.txt
    ;;
  *) echo "check-image.sh: unknown flavour $1" >&2; exit 2 ;;
esac
