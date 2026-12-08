#!/usr/bin/env bash
# Give the sentinel COMMON blocks of Open MPI's mpif-sentinels.h a binding label, so that LFortran-compiled code refers
# to the symbols Open MPI's C library defines (#5 D7). Open MPI recognises MPI_IN_PLACE, MPI_BOTTOM, MPI_STATUS_IGNORE
# and six more by the address of nine named COMMON blocks; LFortran names a COMMON block /blk/
# __module_file_common_block_blk_struct_instance_blk (lfortran/lfortran#18537), so without the label the C side never
# sees a sentinel: MPI_IN_PLACE is reduced as an ordinary buffer, MPI_STATUS_IGNORE written as a status. After each
# `common/<blk>/<var>` line it adds
#
#       bind(C, name='<blk>')                                             &
#      &   :: /<blk>/
#
# (Fortran 2003; the continuation both forms accept, since mpif.h is included from fixed and free form). The label has
# no trailing underscore: Open MPI's configure measures LFortran's plain external names, and libmpi then defines only
# that spelling. check-lfortran.sh --mpi checks MPI_IN_PLACE and MPI_STATUS_IGNORE at build time. Drop this script when
# #18537 is fixed.
#
#   ompi-sentinels.sh <Open MPI source directory>      before configure; exit 1 unless exactly nine blocks were labelled
set -euo pipefail
header=${1:?usage: ompi-sentinels.sh <Open MPI source directory>}/ompi/include/mpif-sentinels.h
if grep -qi 'bind *(c' "$header"; then
  echo "ompi-sentinels.sh: $header already has a binding label: refusing to patch it twice" >&2; exit 1
fi
out=$(mktemp)
n=0
while IFS= read -r line; do
  printf '%s\n' "$line"
  if [[ $line =~ ^\ {6}common/(mpi_fortran_[a-z_]+)/[A-Za-z_]+$ ]]; then
    block=${BASH_REMATCH[1]}
    printf "%-72s&\n" "      bind(C, name='$block')"
    printf '     &   :: /%s/\n' "$block"
    n=$((n + 1))
  fi
done < "$header" > "$out"
if [ "$n" -ne 9 ]; then
  rm -f "$out"
  echo "ompi-sentinels.sh: $n sentinel COMMON blocks in $header, 9 expected: Open MPI changed, check the patch" >&2
  exit 1
fi
cat "$out" > "$header"
rm -f "$out"
echo "ompi-sentinels.sh: 9 sentinel COMMON blocks of $header labelled"
