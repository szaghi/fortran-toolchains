<script setup>
import { data as v } from './versions.data.mts'
</script>

# The environment contract

Every toolchain, an image or a setup action, exports the same environment, so one project script runs on all of them.
`common/check-contract.sh` checks it while each image is built and at the end of every setup action; the *Contract*
workflow checks the published images and the setups on their runners.

| Variable | Meaning |
|---|---|
| `FC`, `CC`, `CXX` | the Fortran compiler; the C and C++ companions: gcc and g++ beside gfortran, nvfortran, ifx and lfortran; amdclang and amdclang++ beside amdflang; Apple clang on macOS |
| `MPIFC`, `MPIRUN`, `HDF5_ROOT` | with MPI (the `full` flavour, the macOS setup's `full`): the MPI Fortran wrapper, the launcher, HDF5 (`include/`, static `lib/`). `check-contract.sh --mpi` builds a program with `use mpi` and `use hdf5`: `use mpi` is the binding every toolchain has (the `lfortran` image has no `mpi_f08`) |
| `TOOLCHAIN` | the toolchain with its version: `linux-gnu-{{ v.mm.GCC }}`, `linux-nvhpc-{{ v.mm.NVHPC }}`, `linux-nvhpc-ng-{{ v.mm.NVHPC_NG.replace(/ng.*/, '') }}`, `linux-oneapi-{{ v.mm.IFX }}`, `linux-amd-{{ v.mm.AFAR }}`, `linux-lfortran-{{ v.mm.LFORTRAN }}`, `macos-gnu`, `windows-gnu`, `linux-bare` |
| `TOOLCHAIN_OS` | `linux`, `macos`, `windows` |
| `TOOLCHAIN_FAMILY` | `gnu`, `nvf` (`linux-nvhpc` and `linux-nvhpc-ng`), `intel`, `amd`, `lfortran`: also the suffix of a project's fobos modes (`tests-$TOOLCHAIN_FAMILY`) |

On `PATH`: `fobis`, `fpm`, `python3` (3.11 or newer), `cmake`, `ninja`, `pkg-config`, and `cpp` (FoBiS resolves
`#ifdef`-guarded `use` lines with it).

A project script that runs on every toolchain reads only these. The fixture's
[`scripts/ci/matrix.sh`](https://github.com/szaghi/fortran-toolchains/blob/main/tests/fixture/scripts/ci/matrix.sh),
which Selftest runs on every toolchain, is an example:

<<< @/../tests/fixture/scripts/ci/matrix.sh{bash}

Run the check in an image:

```bash
docker run --rm -v "$PWD:/repo:ro" -w /repo "$(scripts/build.sh gnu full --tag)" common/check-contract.sh --mpi
```

from a clone of this repository (`scripts/build.sh ... --tag` prints the current tag; `--mpi` for a `full` image).
