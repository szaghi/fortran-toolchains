# Cookbook

Short answers to "how do I ...?" for a project that uses the toolchains. Each recipe ends with the page that holds the
whole story. The outputs shown are real: `docs/tutorial/outputs.sh` produces them in the published images. For
maintaining the toolchains themselves, see [Maintaining](./maintaining).

## Pin a job to one build of an image

Every image is also tagged with its build date. A job that must not move when the image is rebuilt names that tag:

```yaml
jobs:
  test:
    runs-on: ubuntu-24.04
    container: ghcr.io/szaghi/fortran-toolchains:gnu-X.Y-YYYYMMDD     # the date tag of the build to keep
```

The reusable workflows take version-less ids instead and always run the current image: pin by date only for a job of
your own, and expect to move it by hand.

Reference: [Images](/reference/images).

## Move a FoBiS project to another toolchain

The FoBiS scaffold renders a project's workflows from its fobos. The toolchain is one key:

```ini
[scaffold]
toolchain = linux-nvhpc
```

then `fobis scaffold sync`. A project that still names an image (`toolchain_image = ...`) is told by
`fobis scaffold status` to replace it with `toolchain`.

Reference: [Toolchain ids and versioning](/reference/toolchains).

## Test on every compiler, or leave one out

The `matrix` workflow runs the toolchains listed, nothing else:

```yaml
  matrix:
    uses: szaghi/fortran-toolchains/.github/workflows/matrix.yml@v1
    with:
      toolchains: linux-gnu linux-oneapi macos-gnu      # no nvhpc, amd, lfortran, windows
```

With the FoBiS scaffold the list is the `[scaffold]` key `matrix`.

Reference: [`matrix`](/reference/workflows/matrix).

## Give one compiler its own flags

The matrix script builds the fobos mode `tests-$TOOLCHAIN_FAMILY`, so each compiler family has a mode of its own. The
fixture's LFortran mode adds `--cpp`, the nvfortran one `-Mbounds`, the Intel one `-check all`:

```ini
[tests-nvf]
template = common
compiler = nvfortran
cflags   = -c -O0 -g -Mbounds

[tests-lfortran]
template = common
compiler = lfortran
cflags   = -c --cpp -g
```

The families are `gnu`, `nvf`, `intel`, `amd` and `lfortran`.

Reference: [The environment contract](/reference/contract).

## OpenMP with LFortran

LFortran compiles OpenMP directives with `--openmp` into calls to the GOMP ABI and, since 0.71, links LLVM's OpenMP
runtime, libomp, which provides that ABI. The image ships libomp in `/opt/lfortran/lib`, where `lfortran` finds it by
itself: `--openmp` is all a build needs. Do not add `-lgomp`: the program would load two OpenMP runtimes.

<<< @/cookbook/snippets/omp_sum.f90{fortran}

<<< @/tutorial/outputs/omp-lfortran.txt{console}

A FoBiS mode with `openmp = True` passes `--openmp` to the link too, and that links libomp
([#6](https://github.com/szaghi/fortran-toolchains/issues/6)).

Reference: [Images](/reference/images#the-vendors).

## MPI and HDF5 with FoBiS

In a `full` image, a mode with `mpi = True` compiles and links with the image's MPI wrapper; HDF5 is at `/opt/hdf5`,
static, with its link line:

<<< @/cookbook/snippets/hdf5-fobis/fobos{ini}

<<< @/tutorial/outputs/hdf5-fobis.txt{console}

FoBiS does not expand environment variables in a fobos: the path is written out. It is the same in every image.

Reference: [Images: the environment](/reference/images#the-environment).

## HDF5 with CMake

The images' HDF5 is parallel and static. Its own CMake package (found through `HDF5_ROOT`) names MPI, zlib and
threads as link dependencies but does not look for them: find them first, then HDF5 in `CONFIG` mode. CMake's module
mode (`find_package(HDF5)` alone) does not find this build.

<<< @/cookbook/snippets/hdf5-cmake/CMakeLists.txt{cmake}

<<< @/tutorial/outputs/hdf5-cmake.txt{console}

The targets have no namespace: `hdf5_fortran-static`, `hdf5_hl_fortran-static`, `hdf5-static`.

Reference: [Images: the environment](/reference/images#the-environment).

## HDF5 with fpm

fpm's `hdf5` metapackage reads HDF5's pkg-config files, which the images put on `PKG_CONFIG_PATH`:

<<< @/tutorial/outputs/pkg-config.txt{console}

MPI is not on that line, and the library calls MPI: compile and link with the image's MPI wrappers.

<<< @/cookbook/snippets/hdf5-fpm/fpm.toml{toml}

<<< @/tutorial/outputs/hdf5-fpm.txt{console}

Reference: [Images: the environment](/reference/images#the-environment).

## Test a program that opens a window

`display: true` runs the matrix script under a display: on Linux in the `-gui` image under Xvfb with Mesa's llvmpipe
for OpenGL, on Windows with Mesa llvmpipe.

```yaml
  gui:
    uses: szaghi/fortran-toolchains/.github/workflows/matrix.yml@v1
    with:
      toolchains: linux-gnu windows-gnu
      script: scripts/ci/display.sh
      display: true
```

In an image of your own job: `xvfb-run -a -s "-screen 0 1280x1024x24" ./program`.

Reference: [`matrix`](/reference/workflows/matrix).

## Install what the image lacks

Every workflow but `release` installs Ubuntu or Debian packages first with `apt-packages`; `matrix` also takes
`brew-packages` (macOS) and `msys2-packages` (Windows, pacboy notation):

```yaml
    with:
      toolchains: linux-gnu macos-gnu windows-gnu
      apt-packages: libx11-dev
      brew-packages: sdl3
      msys2-packages: sdl3:p
```

With the FoBiS scaffold: `toolchain_packages`, `matrix_brew_packages`, `matrix_msys2_packages`. What every project needs
belongs in the images instead.

Reference: [Reusable workflows](/reference/workflows).

## Use the macOS or Windows toolchain in a job of your own

```yaml
jobs:
  macos:
    runs-on: macos-15
    steps:
    - uses: actions/checkout@v7
    - uses: szaghi/fortran-toolchains/.github/actions/setup-macos@v1
      with:
        flavour: full                 # Open MPI and HDF5 too
    - run: bash scripts/ci/matrix.sh
  windows:
    runs-on: windows-latest
    defaults:
      run:
        shell: msys2 {0}
    steps:
    - uses: actions/checkout@v7
    - uses: szaghi/fortran-toolchains/.github/actions/setup-windows@v1
    - run: bash scripts/ci/matrix.sh
```

Reference: [Setups](/reference/setups).

## Run the CI every night

A nightly run is a `schedule` in the caller; the reusable workflows need nothing:

```yaml
on:
  push:
  schedule:
    - cron: '17 3 * * *'
```

A nightly run catches a new image that breaks the project before the next push does.

Reference: [Reusable workflows](/reference/workflows).

## Show the coverage badge

The `docs` workflow serves `coverage.json` with the site; a README points shields.io at it:

```markdown
![coverage](https://img.shields.io/endpoint?url=https://<owner>.github.io/<project>/coverage.json)
```

The number comes from the `test` job's `coverage-docs` artifact: [tutorial, chapter 5](/tutorial/05-docs).

Reference: [`docs`](/reference/workflows/docs).

## Release with the dependencies inside

`release` bundles the fobos `[dependencies]` in the tarball by default (`bundle-dependencies: true`), so the release
builds with CMake or make without FoBiS and offline. The project's CMake build must read them from its `deps_dir`:

```cmake
add_subdirectory(src/third_party/PENF)
target_link_libraries(my_library PUBLIC PENF)
```

The `install` job then installs the published release on a fresh runner with each build system it carries.

Reference: [`release`](/reference/workflows/release).

## Reproduce a failed job

Run the job's command in the job's image (`$image`, named in the job's log) on a scratch copy of the commit, never on the working tree (the container
runs as root): [tutorial, chapter 7](/tutorial/07-failures).

```bash
docker run --rm -it -v /tmp/repro:/src:ro "$image" \
  bash -c 'cp -r /src /w && cd /w && bash scripts/ci/matrix.sh'
```

Reference: [Image tags and toolchain ids](/reference/tags).

## Run a reusable workflow locally

act 0.2.40 or newer runs the workflows, reusable ones included, on a throwaway git repository of the tree with its
`origin` set to the GitHub repository; the Linux jobs only:

```bash
act push -W .github/workflows/ci.yml -j matrix -P ubuntu-24.04=catthehacker/ubuntu:act-24.04
```

After a release of this repository, delete `~/.cache/act/szaghi-fortran-toolchains@v1`: act does not refetch a moved
tag.

Reference: [Toolchain ids and versioning](/reference/toolchains).
