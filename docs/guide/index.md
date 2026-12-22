# What the toolchains are

fortran-toolchains provides the Fortran build environments of a set of projects: the same compilers, libraries and tools
in their CI and on a developer's machine. It has three parts.

**Images.** One container image per compiler vendor, published at `ghcr.io/szaghi/fortran-toolchains`. An image holds
one compiler, the MPI and HDF5 built by that compiler, and the tools the projects build and document with: FoBiS, fpm,
CMake, ninja, Node, formal, ford. A Fortran module file can only be read by the compiler that wrote it, so an `hdf5` or
`mpi_f08` module built by another compiler is of no use. Each image comes in flavours: `full` (MPI and HDF5), `lite` (the
compiler and the tools) and `gui` (`full` plus Xvfb and Mesa, for programs that open a window).

**Setup actions.** GitHub runs containers on Linux runners only. On macOS and Windows runners, and on a fresh Linux
runner, a composite action of this repository installs the same toolchain: `setup-macos`, `setup-windows`,
`setup-linux-bare`.

**Reusable workflows.** A project's CI is a few calls of this repository's workflows (`test`, `matrix`, `generated`,
`fpm`, `docs`, `release`, `install`). They take a toolchain id such as `linux-gnu` or `macos-gnu`, which carries no
version: the id resolves to the current image or setup, so a version bump here reaches every project without an edit to
its workflows.

```mermaid
flowchart LR
  V[versions.env] --> I[images<br/>gnu, nvhpc, nvhpc-ng, oneapi, amd, lfortran]
  V --> S[setup actions<br/>macOS, Windows, bare Linux]
  I --> W[reusable workflows]
  S --> W
  W --> P[a project's CI]
  I --> L[docker run<br/>on your machine]
```

## Who it is for

The images and workflows are built for the Fortran projects of
[szaghi](https://github.com/szaghi): their versions follow the development machine of those projects, and the
workflows follow the layout the FoBiS scaffold gives them. Any Fortran project can use them; a project with another
layout uses the images directly (`container:`) and its own scripts.

## Where to go next

- The [tutorial](/tutorial/) takes one small project from the image on your machine to CI on every compiler, a
  documentation site and a release.
- The [cookbook](/cookbook/) answers "how do I ...?" in a few lines each.
- The [reference](/reference/) lists the images, the toolchain ids, the environment every toolchain exports, and the
  inputs of every workflow and action.
