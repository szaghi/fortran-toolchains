<script setup>
import { data as v } from '../reference/versions.data.mts'
</script>

# 1. The image is the environment

An image of this repository is a whole Fortran build environment: one compiler, the MPI and HDF5 that compiler built,
and the tools a project builds, tests and documents with. Take the gnu one; its current tag is
`ghcr.io/szaghi/fortran-toolchains:gnu-{{ v.mm.GCC }}` (every tag: [Image tags](/reference/tags)). The commands of the
tutorial name it `$image`:

<pre class="tutorial-image"><code>image=ghcr.io/szaghi/fortran-toolchains:gnu-{{ v.mm.GCC }}</code></pre>

```bash
docker pull "$image"
docker run --rm -it "$image" bash          # a shell inside it
```

From a clone of this repository, `image=$(scripts/build.sh gnu full --tag)` sets the same.

## The compiler

<<< @/tutorial/outputs/compiler.txt{console}

## The environment contract

The image exports the same variables every toolchain exports, images and setup actions alike: the compilers, the MPI
wrapper and launcher, HDF5's prefix, and the toolchain's name and family.

<<< @/tutorial/outputs/contract.txt{console}

A project script that reads only these runs unchanged on every toolchain; chapter 4 uses that. The variables are
described in [The environment contract](/reference/contract).

## MPI and HDF5, built by this compiler

A Fortran module file can be read only by the compiler that wrote it: an `mpi_f08` or `hdf5` module written by
another compiler is of no use. In this image Open MPI and HDF5 are built by its gfortran. The image's own check builds a
program that uses both, with the MPI wrapper, and runs it on two ranks: they write one file with parallel HDF5.

<<< @/tutorial/outputs/check.txt{console}

The same check runs while the image is built: an image whose MPI or HDF5 does not work is never published.

## Why this matters

A CI job that runs in this image (`container:` in GitHub Actions) installs nothing: the environment is the image.
The same image runs on your machine, so a failed CI job can be reproduced exactly (chapter 7). The other vendors'
images (nvfortran, ifx, amdflang, LFortran) have the same layout: [Images](/reference/images).

Next: [a FoBiS project in the image](./02-project).
