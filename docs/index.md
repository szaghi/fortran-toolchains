---
layout: home

hero:
  name: fortran-toolchains
  text: Fortran compilers, ready for CI
  tagline: One compiler with the MPI and HDF5 built by it, in a container image or a setup action, and the reusable GitHub workflows that drive them
  image:
    light: /logo.svg
    dark: /logo-dark.svg
    alt: fortran-toolchains, Dōgubako — a carpenter's toolbox with five tools
  actions:
    - theme: brand
      text: Start here
      link: /guide/
    - theme: alt
      text: Tutorial
      link: /tutorial/
    - theme: alt
      text: View on GitHub
      link: https://github.com/szaghi/fortran-toolchains

features:
  - icon: { light: /icons/compiler-stack.svg, dark: /icons/compiler-stack-dark.svg, width: 48, height: 48 }
    title: One compiler, its MPI, its HDF5
    details: Each image builds Open MPI (or carries the vendor's MPI) and HDF5 with its own compiler, so every module file, mpi_f08 and hdf5 included, is readable by the compiler that uses it.
  - icon: { light: /icons/five-compilers.svg, dark: /icons/five-compilers-dark.svg, width: 48, height: 48 }
    title: Five compilers
    details: gfortran, nvfortran, ifx, amdflang and LFortran on Linux; gfortran on macOS and Windows through setup actions. One toolchain id each, no version in it.
  - icon: { light: /icons/image-environment.svg, dark: /icons/image-environment-dark.svg, width: 48, height: 48 }
    title: The image is the environment
    details: A CI job with container set installs nothing. The compilers, FoBiS, fpm, CMake, Node, formal and the coverage tools are in the image, with the same environment variables on every toolchain.
  - icon: { light: /icons/reusable-workflows.svg, dark: /icons/reusable-workflows-dark.svg, width: 48, height: 48 }
    title: Reusable workflows
    details: Tests with coverage, a script on any toolchains, fpm, generated outputs, the documentation site, releases and their install, each one workflow call pinned to v1.
  - icon: { light: /icons/versions.svg, dark: /icons/versions-dark.svg, width: 48, height: 48 }
    title: Versions from one file
    details: Every component is pinned in versions.env, the versions of the development machine. Each image checks every pin while it builds, and a failed check publishes nothing.
  - icon: { light: /icons/reproduce.svg, dark: /icons/reproduce-dark.svg, width: 48, height: 48 }
    title: CI reproduced locally
    details: The image that ran the failed job runs on your machine with docker run; the reusable workflows run under act.
---
