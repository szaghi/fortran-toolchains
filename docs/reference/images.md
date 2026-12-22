<script setup>
import { data as v } from './versions.data.mts'
</script>

# Images

One image per compiler vendor, published at `ghcr.io/szaghi/fortran-toolchains`. Each image holds one compiler and the
MPI and HDF5 built by that compiler: a Fortran module file (`mpi_f08`, `hdf5`) can be read only by the compiler that
wrote it. Every version below is a pin of `versions.env` ([Pins](/reference/pins)); the tags are listed in
[Image tags and toolchain ids](/reference/tags).

## Flavours

| Flavour | Tag | Contents |
|---|---|---|
| `full` | `<vendor>-<major.minor>` | the compiler, its MPI and HDF5, zlib, LZ4, LZMA, FFTW 3, the tools |
| `lite` | `…-lite` | the compiler and the tools, no HDF5; no MPI, except the one the vendor's SDK carries (HPC-X in nvhpc and nvhpc-ng, oneapi's Intel MPI) |
| `gui` | `…-gui` | `full`, the X11 and Wayland development headers (SDL), Xvfb (`xvfb-run`), Mesa llvmpipe (OpenGL without a GPU) |

Each image is also tagged with its build date (`gnu-{{ v.mm.GCC }}-YYYYMMDD`), to pin a build. A second build on the
same day overwrites the date tag; the version tags are mutable: every project that uses `gnu-{{ v.mm.GCC }}` gets a new
build at its next CI run.

## The vendors

| Vendor | Compiler | MPI | Base |
|---|---|---|---|
| `gnu` | gfortran {{ v.GCC }} (the official `gcc:{{ v.GCC }}` image) | Open MPI {{ v.OPENMPI }}, built by gfortran | Debian |
| `nvhpc` | nvfortran {{ v.NVHPC }} (NVIDIA HPC SDK) | HPC-X Open MPI, bundled; CUDA {{ v.CUDA }} and the math libraries (cuFFT, cuBLAS, ...) | Ubuntu {{ v.UBUNTU }} |
| `nvhpc-ng` | nvfortran {{ v.NVHPC_NG }}, the next generation (beta), built on LLVM's flang | HPC-X Open MPI, bundled; CUDA {{ v.CUDA_NG }} and the math libraries | Ubuntu {{ v.UBUNTU }} |
| `oneapi` | ifx {{ v.IFX }} | Intel MPI {{ v.INTEL_MPI }} | Ubuntu {{ v.UBUNTU }}, gcc for the C side |
| `amd` | amdflang from AMD's AFAR drop {{ v.AFAR }}; amdclang and amdclang++ for C and C++ | Open MPI {{ v.OPENMPI }}, built by amdflang | Ubuntu {{ v.UBUNTU }} |
| `lfortran` | LFortran {{ v.LFORTRAN }} (built from a commit of its main), gcc and g++ as the C side and the linker | Open MPI {{ v.OPENMPI }}, built by LFortran: `mpif.h` and `use mpi`, no `mpi_f08` | Ubuntu {{ v.UBUNTU }} |

HDF5 is the same in every `full` image: {{ v.HDF5 }} (develop, commit `{{ v.HDF5_COMMIT.slice(0, 8) }}`), built by the
image's compiler, parallel, with the Fortran and high-level interfaces, static only, with the deflate filter.

- **nvhpc**: compile and CPU runs only, the hosted runners have no GPU. The SDK is trimmed of what compiling and CPU
  runs do not need: profilers, examples, NCCL, NVSHMEM, CUDA forward compatibility, the static math libraries. Its apt
  package also pulls Ubuntu's gfortran 13, which the image does not use.
- **nvhpc-ng**: a beta, for trying a project on the compiler that will replace `nvhpc`'s. The two do not share `.mod`
  files or runtime. Same family (`nvf`) and driver flags, but `-acc=multicore` and `-acc=host` are not implemented: the
  compiler only warns and drops the directives, so the program runs serially. Trimmed as `nvhpc`.
- **amd**: OpenMP offload compiles and links for any AMD GPU target (`--offload-arch`, `-lamdhip64`) and runs on the
  host. The drop is trimmed to its LLVM toolchain and HIP runtime (27.6 GB to 1.2 GB).
- **lfortran**: alpha. Its Open MPI has `mpif.h` and `use mpi` but no `mpi_f08`: Open MPI 5.0 builds `mpi_f08` only
  with a compiler extension LFortran does not have. The image's `mpifort` adds `--implicit-interface`, since `use mpi`
  declares no interface for the routines with a buffer argument (`MPI_Send`, `MPI_Allreduce`, ...). Its sentinel
  COMMON blocks carry `BIND(C)` labels, so that `MPI_IN_PLACE` and `MPI_STATUS_IGNORE` work
  ([#5](https://github.com/szaghi/fortran-toolchains/issues/5), lfortran/lfortran#18537). A `.F90`
  file is preprocessed only with `--cpp`; `--openmp` links LLVM's libomp, shipped in `/opt/lfortran/lib` (conda's llvm-openmp
  of the build environment; LFortran's code calls the GOMP ABI, which libomp provides): no `-lgomp`
  ([#6](https://github.com/szaghi/fortran-toolchains/issues/6)).

## The tools

In every flavour of every image:

| Tool | Version | Where |
|---|---|---|
| FoBiS | {{ v.FOBIS }} | venv `/opt/venv` |
| ford, formal | {{ v.FORD }}, {{ v.FORMAL }} | venv |
| numpy, h5py | {{ v.NUMPY }}, {{ v.H5PY }} | venv (h5py bundles its own serial HDF5, distinct from `/opt/hdf5`) |
| fpm | {{ v.FPM }} | `/opt/tools/bin` |
| CMake, ninja | {{ v.CMAKE }}, {{ v.NINJA }} | `/opt/cmake/bin`, `/opt/tools/bin` |
| Node and npm | {{ v.NODE }} | `/opt/tools` |
| ShellCheck | {{ v.SHELLCHECK }} | `/opt/tools/bin` |
| zsh, fish, PowerShell | {{ v.ZSH }}, {{ v.FISH }}, {{ v.PWSH }} | for the projects' shell tests |

and git, jq, GNU awk, make, pkg-config, curl from the distribution.

## The environment

A job with `container:` set installs nothing; the image sets:

- `PATH`: the compilers, the tools, the MPI wrappers (`mpifort`, `mpicc`, `mpirun`; Intel's `mpiifx` too), the HDF5
  tools, and the SDK environment the vendors' own scripts would set (`NVHPC_ROOT`, the CUDA and math libraries;
  `CMPLR_ROOT`, `I_MPI_ROOT`), since no CI step sources them;
- `HDF5_ROOT=/opt/hdf5`: HDF5's own CMake package, `find_package(HDF5 CONFIG)`. HDF5 is parallel and static, and its
  package names MPI, zlib and threads as link dependencies without finding them: find those first. CMake's module mode
  (`find_package(HDF5)` without `CONFIG`) does not find this build. The recipe:
  [HDF5 with CMake](/cookbook/#hdf5-with-cmake);
- `PKG_CONFIG_PATH` with `/opt/hdf5/lib/pkgconfig`: fpm's `hdf5 = "*"` metapackage finds HDF5 there. HDF5 is static
  only, so its `.pc` files carry the whole link line in `Libs`, also without `--static`; MPI is not in it, so fpm
  compiles and links with the MPI wrappers ([HDF5 with fpm](/cookbook/#hdf5-with-fpm));
- with Open MPI (`gnu`, `amd`, HPC-X in `nvhpc` and `nvhpc-ng`): `OMPI_ALLOW_RUN_AS_ROOT=1`, `OMPI_ALLOW_RUN_AS_ROOT_CONFIRM=1`
  (containers run as root) and oversubscription by default (`mpirun -np 4` on a 2-core runner); Intel MPI needs neither;
- git's `safe.directory = *` (system configuration): `actions/checkout` marks the workspace safe only in a temporary
  `HOME`, so without it every later `git` of the job dies with "detected dubious ownership".

The variables every toolchain exports, images and setups alike, are the [environment contract](/reference/contract).

The static HDF5 link line is `-lhdf5_fortran -lhdf5_f90cstub -lhdf5 -lz -ldl -lm`. A GUI program runs under Xvfb in a
`-gui` image: `xvfb-run -a -s "-screen 0 1280x1024x24" <program>` (24-bit; the default screen is 640 x 480, 8-bit).

## Sizes

Compressed (pulled) sizes when last measured: `gnu` 0.9 GB, `amd` 0.85 GB (3.6 GB on disk), `lfortran-…-lite` 0.5 GB
(2.1 GB on disk), `oneapi` 1.7 GB, `nvhpc` 3.9 GB (9 GB on disk). A hosted `ubuntu-24.04` runner has about 86 GB free.

## Checked while built

Each flavour checks itself in its Dockerfile, so a broken image is never pushed:

- every tool at its pin (`common/check-versions.sh`), in every flavour;
- in every `full`: `check.f90` built by the image's MPI Fortran wrapper and run on 2 ranks (the `mpi` and `hdf5`
  modules, a parallel HDF5 file written collectively and read back, the deflate filter), an `MPI_Allreduce` through
  `mpi_f08` (except in `lfortran`), and the LZ4 and LZMA link (`common/check-image.sh`);
- in every `-gui`: an X server under Xvfb with Mesa's llvmpipe;
- the [environment contract](/reference/contract) (`common/check-contract.sh`);
- the vendor's own checks: `amd/check-amd.sh` (OpenMP host and offload, C++, a static library),
  `lfortran/check-lfortran.sh` (module directories, `--cpp`, `bind(C)`, OpenMP, `-lz`; in `full`, MPI through
  `mpif.h` and `use mpi` with exact values, `MPI_IN_PLACE` and `MPI_STATUS_IGNORE` included).

How the images are built is in [Scripts](/reference/scripts#build-sh).
