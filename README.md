# fortran-toolchains

Container images of the Fortran toolchains used to build and test my projects, in CI and anywhere else: each image is
one compiler with the MPI and HDF5 built by it, so every Fortran module file (`mpi_f08`, `hdf5`) is readable by the
compiler of the image. Every version is the latest installed on my development machine (`versions.env`), and the
images check it while building. The plan (more vendors, macOS/Windows setups, reusable workflows) is in
[ROADMAP.md](ROADMAP.md).

| Image | Contents |
|---|---|
| `ghcr.io/szaghi/fortran-toolchains:gnu-16.2` | gfortran 16.2.0 (official `gcc:16.2.0`, Debian trixie); Open MPI 5.0.11 (`mpi_f08`); HDF5 2.3.0, develop `ab5df552`: parallel, Fortran, high-level, static, deflate; zlib, LZ4, LZMA, FFTW 3; the tools |
| `ghcr.io/szaghi/fortran-toolchains:gnu-16.2-lite` | gfortran 16.2.0 and the tools: no MPI, no HDF5 |
| `ghcr.io/szaghi/fortran-toolchains:gnu-16.2-gui` | `gnu-16.2` + the X11/Wayland development headers (SDL), Xvfb (`xvfb-run`), Mesa llvmpipe (OpenGL without a GPU) |
| `ghcr.io/szaghi/fortran-toolchains:nvhpc-26.9` | nvfortran 26.9 (NVIDIA HPC SDK, Ubuntu 24.04), its HPC-X Open MPI 5.0 and CUDA 13.3, math libraries (cuFFT, cuBLAS, ...); HDF5 2.3.0 built by nvfortran; zlib, LZ4, LZMA, FFTW 3; the tools. Compile and CPU runs: the hosted runners have no GPU. Also `-lite` (no HDF5), `-gui` |
| `ghcr.io/szaghi/fortran-toolchains:amd-24.4` | amdflang from AMD's AFAR drop 24.4.0 (TheRock, ROCm 10.3; Thera's compiler), amdclang/amdclang++ for the C side (Ubuntu 24.04); Open MPI 5.0.11 (`mpi_f08`) and HDF5 2.3.0 built by them; zlib, LZ4, LZMA, FFTW 3; the tools. OpenMP offload compiles and links for any AMD GPU target (`--offload-arch`, `-lamdhip64`) and runs on the host. The drop's 27.6 GB are trimmed to its LLVM toolchain and HIP runtime (1.2 GB). Also `-lite` (no MPI, no HDF5), `-gui` |
| `ghcr.io/szaghi/fortran-toolchains:lfortran-0.69-lite` | LFortran 0.69.0 (alpha; conda-forge's build, its env trimmed from 1.4 GB to 187 MB) with Ubuntu 24.04's gcc/g++ 13 as the C side and the linker (`LFORTRAN_LINKER=gcc`: the package's own clang finds no Ubuntu library), zlib; the tools. `lite` only: Open MPI built by LFortran 0.69.0 gives wrong results ([#5](https://github.com/szaghi/fortran-toolchains/issues/5)), so there is no MPI, HDF5 or `-gui` yet. `.F90` needs `--cpp`; OpenMP links with `-lgomp` (LFortran calls the GOMP ABI and adds no OpenMP library itself) |
| `ghcr.io/szaghi/fortran-toolchains:oneapi-2026.2` | Intel ifx 2026.2.0 and Intel MPI 2021.19.0 (Ubuntu 24.04, gcc 13 for the C side); HDF5 2.3.0 built by ifx; zlib, LZ4, LZMA, FFTW 3; the tools. Also `-lite` (no Intel MPI development files, no HDF5), `-gui` |

**The tools**, in every image: FoBiS 3.19.2, ford 7.0.13, formal 0.2.21, numpy 2.5.3, h5py 3.16.0 (venv `/opt/venv`);
fpm 0.13.0, CMake 4.4.4, ninja 1.13.2, Node 24.13.0 + npm, ShellCheck 0.9.0, zsh 5.9, fish 4.9.3, PowerShell 7.7.0;
git, jq, GNU awk, make, pkg-config, curl.

The same stack as the workstations (Lmod `gcc/16.2.0`, `openmpi/5.0.11-gnu16.2.0`, ADAM's `lib/hdf5/develop/gnu/16.2.0`),
but HDF5 has the deflate filter. Each image is also tagged with its build date (`gnu-16.2-20261111`) to pin a build.

Compressed (pulled) sizes: `gnu-16.2` 0.9 GB, `amd-24.4` 0.85 GB (3.6 GB on disk), `lfortran-0.69-lite` 0.5 GB (2.1 GB
on disk), `oneapi-2026.2` 1.7 GB, `nvhpc-26.9` 3.9 GB (9 GB on disk; a hosted
`ubuntu-24.04` runner has 86 GB free on `/`). The NVIDIA SDK is trimmed of what compiling and CPU runs do not need: profilers,
examples, NCCL, NVSHMEM, CUDA forward compatibility, the static math libraries.

## Use in GitHub Actions

```yaml
jobs:
  test:
    runs-on: ubuntu-24.04
    container: ghcr.io/szaghi/fortran-toolchains:gnu-16.2
    steps:
    - uses: actions/checkout@v5
    - run: fobis fetch && fobis build --mode tests-gnu-debug && bash scripts/run_tests.sh
```

Nothing is installed when the job runs. The images set:

- `PATH`: the compilers, the tools (`/opt/tools/bin`, `/opt/cmake/bin`, the venv), the MPI wrappers (`mpifort`,
  `mpicc`, `mpirun`; Intel's `mpiifx` too) and the HDF5 tools; the SDK environment their own scripts would set
  (`NVHPC_ROOT`, the CUDA and math libraries; `CMPLR_ROOT`, `I_MPI_ROOT`), since no CI step sources them;
- `HDF5_ROOT=/opt/hdf5` (CMake's `find_package(HDF5)`); a FoBiS varset points at `/opt/hdf5/lib` and `/opt/hdf5/include`
- `PKG_CONFIG_PATH` with `/opt/hdf5/lib/pkgconfig`: fpm's `hdf5 = "*"` metapackage finds HDF5 there. The library is static
  only, so its `.pc` files carry the whole link line (`hdf5_f90cstub`, `m`, `dl`, `z`) in `Libs`, also without `--static`
  (static libraries: link `hdf5_fortran hdf5_f90cstub hdf5 z dl m`);
- with Open MPI (`gnu`, `amd`, `nvhpc`'s HPC-X): `OMPI_ALLOW_RUN_AS_ROOT=1`, `OMPI_ALLOW_RUN_AS_ROOT_CONFIRM=1` (containers
  run as root) and oversubscription by default (`mpirun -np 4` on a 2-core runner); Intel MPI needs neither;
- git `safe.directory = *` (system config): `actions/checkout` marks the workspace safe only in a temporary `HOME`, so
  without it every later `git` of the job dies with "detected dubious ownership" (root on a checkout owned by the runner
  user).

A GUI program runs under Xvfb in `gnu-16.2-gui`: `xvfb-run -a -s "-screen 0 1280x1024x24" <program>` (24-bit; the
default screen is 640 x 480, 8-bit).

## The environment contract

Every toolchain, an image or a setup action, exports the same environment, so one project script runs on all of them
(`common/check-contract.sh` checks it at build time in every image and at the end of every setup action; the
*Contract* workflow checks the published images and the setups on their runners):

| Variable | Meaning |
|---|---|
| `FC`, `CC`, `CXX` | the Fortran compiler; the C/C++ companions (gcc/g++ beside gfortran, nvfortran, ifx and lfortran; amdclang/amdclang++ beside amdflang; Apple clang on macOS) |
| `MPIFC`, `MPIRUN`, `HDF5_ROOT` | with MPI (the `full` flavour): the MPI Fortran wrapper, the launcher, HDF5 (`include/`, static `lib/`) |
| `TOOLCHAIN` | the toolchain id: `linux-gnu-16.2`, `linux-nvhpc-26.9`, `linux-oneapi-2026.2`, `linux-amd-24.4`, `linux-lfortran-0.69`, `macos-gnu`, `windows-gnu`, `linux-bare` |
| `TOOLCHAIN_OS`, `TOOLCHAIN_FAMILY` | `linux`, `macos`, `windows`; `gnu`, `nvf`, `intel`, `amd`, `lfortran` (also the suffix of the fobos modes: `tests-$TOOLCHAIN_FAMILY`) |

and `fobis`, `fpm`, `python3` (>= 3.11), `cmake`, `ninja`, `pkg-config`, `cpp` (FoBiS resolves `#ifdef`-guarded `use`
lines with it) on `PATH`.

## Without an image: macOS, Windows, a fresh Linux runner

Containers run only on Linux runners, so the other platforms get a composite action of this repository:

```yaml
- uses: szaghi/fortran-toolchains/.github/actions/setup-macos@v1      # macos-15; with: {flavour: full} adds Open MPI, HDF5
- uses: szaghi/fortran-toolchains/.github/actions/setup-windows@v1    # windows-latest; steps then use shell: msys2 {0}
- uses: szaghi/fortran-toolchains/.github/actions/setup-linux-bare@v1   # a fresh ubuntu-24.04 (installer tests)
```

- **macOS**: Homebrew gcc (the major of the `GCC` pin; `FC=gfortran-16`), fpm, ninja, pkg-config; CMake and FoBiS at
  their pins; `full`: Homebrew Open MPI and HDF5 at the pinned commit built from source, cached. `CC`/`CXX` are Apple
  clang.
- **Windows**: MSYS2 UCRT64 gfortran, fpm, CMake, ninja, pkgconf, Python, FoBiS at its pin. Lite only (no MPI).
- **Fresh Linux**: gcc/g++/gfortran at the exact GCC pin, built by this repository from the GNU release (its signature
  and sha256 checked) and published as its release asset (`setup/linux-bare-gcc.env`, the `GCC` workflow), at
  `/opt/gcc/bin/<GCC>` as on the WSL box; CMake, ninja, fpm, FoBiS at their pins. No PPA: a runner depends on no
  third-party package source, only on Ubuntu's archive and this repository.

Homebrew and MSYS2 are rolling: they cannot install an exact version (the fresh Linux setup's GCC is exact). A component within the major of its pin
is accepted with a warning annotation; another major fails the job (`check-versions.sh --policy major`).

## Reusable workflows

A project's CI is a few calls of this repository's workflows, pinned to the major tag `v1`:

```yaml
jobs:
  test:                       # tests with coverage in an image; the coverage-docs artifact for the docs
    uses: szaghi/fortran-toolchains/.github/workflows/test.yml@v1
  matrix:                     # a project script on any toolchains, any OS
    uses: szaghi/fortran-toolchains/.github/workflows/matrix.yml@v1
    with:
      toolchains: linux-gnu linux-nvhpc linux-oneapi macos-gnu windows-gnu
      script: scripts/ci/matrix.sh
  docs-examples:              # committed outputs must match their sources
    uses: szaghi/fortran-toolchains/.github/workflows/generated.yml@v1
    with:
      command: bash scripts/docs_examples.sh
      paths: docs/examples
  fpm:                        # fpm test and release build, with the toolchain's compilers
    uses: szaghi/fortran-toolchains/.github/workflows/fpm.yml@v1
```

The documentation and the releases are workflows of their own, as in the FoBiS scaffold:

```yaml
# docs.yml: after CI, the site built with CI's coverage and deployed to Pages from the default branch
on:
  workflow_run:
    workflows: [CI]
    types: [completed]
  workflow_dispatch:
permissions:
  contents: read
  actions: read             # the coverage-docs artifact of the CI run
  pages: write
  id-token: write
jobs:
  docs:
    uses: szaghi/fortran-toolchains/.github/workflows/docs.yml@v1
```

```yaml
# release.yml: the pushed tag's release, then the release installed on a fresh runner
on:
  push:
    tags: ['v[0-9]+.[0-9]+.[0-9]+']
permissions:
  contents: write
jobs:
  release:
    uses: szaghi/fortran-toolchains/.github/workflows/release.yml@v1
  install:
    needs: release
    uses: szaghi/fortran-toolchains/.github/workflows/install.yml@v1
    with:
      tag: ${{ github.ref_name }}
```

A called workflow gets at most the permissions its caller grants, and GitHub checks every job's request at startup,
before any `if`: `docs` needs the four above even with `deploy: false`, `release` `contents: write` even with
`dry-run`; a smaller grant fails the whole run before it starts. The install job is the caller's because a release published with `GITHUB_TOKEN` starts no workflow.

| Workflow | What it does | Main inputs |
|---|---|---|
| `test.yml` | `FoBiS.py fetch` (when the project has dependencies), the coverage command (the scaffold's `makecoverage-analysis`), the coverage as output and summary, the coverage outputs under `docs/` packed for the docs (failing on an empty list) | `toolchain`, `command`, `pack-coverage` |
| `matrix.yml` | the project script on each toolchain: Linux ones in the images, macOS and Windows through the setup actions; a display for GUI programs (Linux: the `-gui` image under Xvfb; Windows: Mesa llvmpipe) | `toolchains`, `script`, `display`, `*-packages`, `artifacts` |
| `generated.yml` | the project's regeneration in an image, then any change or new file under the paths fails with the diff (docs examples, doctests) | `command`, `paths` |
| `fpm.yml` | `fpm test`, `fpm build --profile release`, with `FPM_FC`/`FPM_CC`/`FPM_CXX` from the toolchain | `toolchain`, `test-command`, `build-command` |
| `docs.yml` | the site built in an image (`npm run docs:build`: formal through `predocs:build`, then VitePress) with the coverage badge (`docs/public/coverage.json`, a shields endpoint) from test's `coverage-docs` artifact (of the triggering run, else of this run, else the coverage command runs here), deployed to Pages from the default branch only (a 30-minute deployment limit) | `build-command`, `site`, `coverage`, `deploy` |
| `release.yml` | the tag's GitHub release: the tarball `<name>-<tag>.tar.gz` (`scripts/release-tarball.sh`; with a fobos `[dependencies]`, the dependencies fetched by FoBiS and bundled, so CMake and make builds of the release need neither FoBiS nor a network), the tag's `CHANGELOG.md` section as notes (`scripts/release-notes.py`), the assets (`scripts/install.sh`, the one-line installer); `dry-run` uploads them as an artifact instead | `assets`, `excludes`, `changelog`, `bundle-dependencies` (default `true`), `dry-run`, `artifact-name` |
| `install.yml` | a published release installed on a fresh runner (the linux-bare toolchain) through its installer, with each build system the tarball carries: the one-line installer of FoBiS#217 (`install.sh --version` = `install.sh 2`) once per build system with FoBiS off PATH (it bootstraps it), the pkg-config files checked and `--uninstall` (`scripts/install-check.sh`), then the piped one-liner with its default build; an older installer builds make, cmake, fobis, and fpm builds the `fpm.toml` | `tag`, `repository`, `builds` |

Every workflow but `install.yml` takes `working-directory` (the project inside the repository), and every one but
`release.yml` `apt-packages`. A nightly run is a
caller's `schedule` on any of them.

**Toolchain ids carry no version** (`linux-gnu`, `linux-nvhpc`, `linux-oneapi`, `linux-amd`, `linux-lfortran`, `macos-gnu`,
`windows-gnu`): the workflows resolve them to the current images (`scripts/plan.sh`, from `versions.env`), so a version
bump reaches every project without touching its workflows. A Linux id resolves to the `full` image, or to `lite` for a
vendor without one (`linux-lfortran`: no MPI, no HDF5; with `display: true` its plan fails, there is no `-gui`).

**Versions**: the workflows use this repository's actions and scripts from a checkout at their input `toolchains-ref`,
default `v1`, the major tag the callers pin; `scripts/release.sh X.Y.Z` tags a release and moves `v1` once Build,
Contract, Selftest and Site are green on it. The *Selftest* workflow calls every workflow on `tests/fixture` with
`toolchains-ref: ''` (this checkout), on all toolchains: the reusable workflows' gate.

## Locally

```bash
docker run --rm -it -v $PWD:/work -w /work ghcr.io/szaghi/fortran-toolchains:gnu-16.2 bash
```

A CI failure is reproduced with the same image, the same toolchain.

## Build

```bash
scripts/build.sh gnu full          # ghcr.io/szaghi/fortran-toolchains:gnu-16.2
scripts/build.sh gnu lite          # ...:gnu-16.2-lite
scripts/build.sh gnu gui           # ...:gnu-16.2-gui
scripts/build.sh nvhpc full        # ...:nvhpc-26.9      (oneapi: ...:oneapi-2026.2)
scripts/build.sh gnu full --tag    # print the tag; --build-args prints the build arguments
```

One Dockerfile per vendor (`gnu/`, `nvhpc/`, `oneapi/`, `amd/`, `lfortran/`), the flavours as its build targets, the versions as build
arguments from `versions.env`, the build context the repository root: the recipes every vendor shares (base packages,
tools, venv, HDF5, checks) are the scripts of `common/`. `gnu` builds on the official `gcc` image (Debian) and compiles
Open MPI; `nvhpc` and `oneapi` build on Ubuntu (the WSL box's) and install the vendor's SDK from its apt repository at
the exact WSL version; `amd` builds on Ubuntu from AMD's AFAR drop (a tarball, md5-checked, kept in a BuildKit cache
mount so a local rebuild does not download it again; `amd/afar-trim.sh` keeps 1.2 GB of its 27.6 GB) and compiles
Open MPI with amdflang; `lfortran` builds on Ubuntu with conda-forge's LFortran, installed by micromamba at the exact
build and trimmed by `lfortran/trim.sh` to the compiler, its runtime and the libraries they load (`lite` only). A cold `gnu` build takes about 5 minutes on 16 cores; `nvhpc` downloads 5 GB, `amd` 11.7 GB. The *Build* workflow builds and pushes
every (vendor, flavour) when a vendor directory, `common/`, `versions.env`, `scripts/build.sh` or the workflow changes on
`main`, or on demand.

Each flavour checks itself while building, so a broken image is never pushed: every tool at its `versions.env` pin
(`common/check-versions.sh`); in every `full`, `check.f90` built by the image's MPI Fortran wrapper (the `mpi_f08` and
`hdf5` modules, a parallel HDF5 file written by 2 ranks, the deflate filter) and the LZ4/LZMA link; in every `-gui`, an
X server under Xvfb with Mesa's llvmpipe (`common/check-image.sh`).

## Versions

`versions.env` holds every version, each the latest installed on the WSL development box. `scripts/wsl-versions.sh`
(run there) compares the two and exits 1 on any drift; `scripts/wsl-versions.sh --write` rewrites `versions.env` from
WSL. When CI needs a newer tool than WSL has, WSL is upgraded first; the images follow. A component that only CI has
is pinned CI-only: the AFAR drop of the `amd` image (`AFAR`, `AFAR_BUILD`, `AFAR_MD5`) and the LFortran of the
`lfortran` image (`LFORTRAN`, `LFORTRAN_BUILD`: conda-forge's build; `MICROMAMBA`, which installs it), which WSL does not
install; `scripts/wsl-versions.sh` lists them as such and `--write` keeps it, then runs `scripts/check-pins.sh`, which checks
that every pin can be fetched where the images and setups fetch it (also the first job of Build, Contract and Selftest:
a pin that cannot be fetched fails there in seconds). What to upgrade on WSL first:
`scripts/upstream-versions.py` compares what WSL has with the newest stable upstream release of each component (GNU's
release directories, the GitHub releases or tags, NVIDIA's and Intel's apt repositories, PyPI, nodejs.org, Ubuntu's
LTS list), and each CI-only pin with an upstream (LFortran: conda-forge's newest build) with it, `--json` for a document, `--strict` to exit 1 when something newer exists. `--install NAME[=VERSION]...`
(or `--install all`, everything newer) prints how each would be installed on WSL, where it is installed today: pipx,
nvm, a release binary in `~/.local/bin`, apt (sudo), NVIDIA's `.deb`, or a source build of GCC and Open MPI into `/opt`
with its Lmod modulefile; `--yes` runs it (logs in `~/.cache/fortran-toolchains/install/`). Ubuntu, zsh and ADAM's
HDF5, numpy and h5py are never installed by it. Then `scripts/wsl-versions.sh --write`. A new vendor is a directory
with its Dockerfile, a version rule in `scripts/build.sh`, and an entry in the workflow's matrix and `paths` filter.
