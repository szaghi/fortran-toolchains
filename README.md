# fortran-toolchains

[![Build](https://github.com/szaghi/fortran-toolchains/actions/workflows/build.yml/badge.svg)](https://github.com/szaghi/fortran-toolchains/actions/workflows/build.yml)
[![Selftest](https://github.com/szaghi/fortran-toolchains/actions/workflows/selftest.yml/badge.svg)](https://github.com/szaghi/fortran-toolchains/actions/workflows/selftest.yml)
[![Site](https://github.com/szaghi/fortran-toolchains/actions/workflows/site.yml/badge.svg)](https://szaghi.github.io/fortran-toolchains/)

Fortran build environments for CI and for your machine: **one compiler with the MPI and HDF5 built by it**, in a
container image or a setup action, and the **reusable GitHub workflows** that drive them. Every Fortran module file
(`mpi_f08`, `hdf5`) is readable by the compiler of its toolchain, and every version is pinned in one file,
`versions.env`, and checked while each image is built.

**Documentation: https://szaghi.github.io/fortran-toolchains/**: a [tutorial](https://szaghi.github.io/fortran-toolchains/tutorial/)
from the image to a release, a [cookbook](https://szaghi.github.io/fortran-toolchains/cookbook/), and the
[reference](https://szaghi.github.io/fortran-toolchains/reference/).

## The toolchains

| Toolchain id | What runs |
|---|---|
| `linux-gnu` | gfortran, Open MPI and HDF5 built by it (Debian) |
| `linux-nvhpc` | nvfortran (NVIDIA HPC SDK), HPC-X Open MPI, CUDA, HDF5 built by nvfortran (Ubuntu) |
| `linux-nvhpc-ng` | NVIDIA's next-generation nvfortran (beta, built on LLVM's flang), HPC-X Open MPI, CUDA, HDF5 built by it (Ubuntu) |
| `linux-oneapi` | ifx, Intel MPI, HDF5 built by ifx (Ubuntu) |
| `linux-amd` | amdflang from AMD's AFAR drop, Open MPI and HDF5 built by it, OpenMP offload (Ubuntu) |
| `linux-lfortran` | LFortran, gcc as the C side, Open MPI (`mpif.h`, `use mpi`; no `mpi_f08`) and HDF5 built by it ([#5](https://github.com/szaghi/fortran-toolchains/issues/5)) |
| `macos-gnu`, `windows-gnu` | gfortran through a setup action (Homebrew, MSYS2) |

The Linux ones are images at `ghcr.io/szaghi/fortran-toolchains:<vendor>-<version>`, in three flavours: `full` (MPI,
HDF5), `-lite` (the compiler and the tools), `-gui` (Xvfb, Mesa). Every image also carries FoBiS, fpm, CMake, ninja,
Node, formal and ford. The current tags and versions:
[Image tags](https://szaghi.github.io/fortran-toolchains/reference/tags) and
[Pins](https://szaghi.github.io/fortran-toolchains/reference/pins).

## Use

A project's CI is a few calls of the reusable workflows, pinned to `v1`; the ids carry no version, so a new compiler
here reaches the project at its next run:

```yaml
jobs:
  test:                       # tests with coverage in an image
    uses: szaghi/fortran-toolchains/.github/workflows/test.yml@v1
  matrix:                     # a project script on every toolchain
    uses: szaghi/fortran-toolchains/.github/workflows/matrix.yml@v1
    with:
      toolchains: linux-gnu linux-nvhpc linux-oneapi linux-amd linux-lfortran macos-gnu windows-gnu
```

The same image runs on your machine, so a failed CI job reproduces exactly:

```bash
docker run --rm -it -v "$PWD:/src:ro" ghcr.io/szaghi/fortran-toolchains:<tag> bash
```

The workflows (tests, matrix, generated outputs, fpm, docs, release, install), the environment every toolchain exports
and the setups: [Reusable workflows](https://szaghi.github.io/fortran-toolchains/reference/workflows),
[The environment contract](https://szaghi.github.io/fortran-toolchains/reference/contract),
[Setups](https://szaghi.github.io/fortran-toolchains/reference/setups).

## Build and maintain

```bash
scripts/build.sh gnu full            # build an image; --tag prints its tag
scripts/wsl-versions.sh              # versions.env against the development machine
scripts/check-pins.sh                # every pin fetchable
scripts/release.sh X.Y.Z --push      # release the workflows: tag, move v1
```

Every procedure: [Maintaining](https://szaghi.github.io/fortran-toolchains/cookbook/maintaining). Where it is going:
[ROADMAP.md](ROADMAP.md), tracked in [#2](https://github.com/szaghi/fortran-toolchains/issues/2).
