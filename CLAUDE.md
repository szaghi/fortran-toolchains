# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repo is

Container images of the Fortran toolchains that the projects under `~/fortran/` use in CI and to reproduce CI locally.
Each image is **one compiler plus the MPI and HDF5 built by that compiler**, so every `.mod` (`mpi_f08`, `hdf5`) is
readable by the image's compiler. One Dockerfile per vendor: `gnu/` (gfortran 16.2.0, Open MPI 5.0.11), `nvhpc/`
(nvfortran 26.9, HPC-X, CUDA 13.3), `nvhpc-ng/` (NVIDIA's next-generation nvfortran 26.11ng-beta, on LLVM's flang,
HPC-X, CUDA 13.4), `oneapi/` (ifx 2026.2.0, Intel MPI 2021.19.0), `amd/` (amdflang from the AFAR
drop 24.4.0, Open MPI 5.0.11; CI-only, not on WSL), each with HDF5 develop `ab5df552` (2.3.0) built by its compiler;
three flavours, published as `ghcr.io/szaghi/fortran-toolchains:<vendor>-<major.minor>`
(`full`), `…-lite`, `…-gui`, each also tagged `<tag>-YYYYMMDD`. `lfortran/` (LFortran built from a commit of its main,
gcc/g++ as C side and linker; CI-only) has Open MPI with `mpif.h` and `use mpi` only, no `mpi_f08` (#5 D7). Where it is going (more vendors, macOS/Windows setups,
reusable workflows, a thin FoBiS scaffold): `ROADMAP.md`, tracked in issue #2.

## Commands

```bash
# build an image (versions from versions.env; gnu ~5 min cold on 16 cores; nvhpc downloads 5 GB)
scripts/build.sh gnu full --build-arg JOBS=16      # :gnu-16.2      (lite, gui: :gnu-16.2-lite, :gnu-16.2-gui)
scripts/build.sh nvhpc full                        # :nvhpc-26.9    (oneapi full: :oneapi-2026.2)
REGISTRY=local scripts/build.sh gnu lite           # tag local:gnu-16.2-lite instead of ghcr.io/...
scripts/build.sh gnu full --tag                    # the tag; --build-args: the KEY=VALUE build arguments

# the versions rule: versions.env vs the WSL box (exit 1 on drift); --write rewrites versions.env from WSL
scripts/wsl-versions.sh
# what is newer upstream than WSL (WSL from `wsl-versions.sh --print`; --json, --strict exits 1 when anything is newer)
scripts/upstream-versions.py
# every pin fetchable where the recipes fetch it (nothing downloaded; also the first CI job): before pushing a pin change
scripts/check-pins.sh
# move the lfortran image to another commit of LFortran's main (default its head): versions.env, pixi.lock, pins
lfortran/bump.sh [<commit>]
# install on WSL: the plan only, then --yes runs it (sudo for apt/.deb; GCC/Open MPI built with nice, half the cores)
scripts/upstream-versions.py --install all          # or NAME[=VERSION]...; then scripts/wsl-versions.sh --write

# rerun the checks in a built image (the same commands the Dockerfile runs)
docker run --rm ghcr.io/szaghi/fortran-toolchains:gnu-16.2 bash -c 'cd /tmp \
  && mpifort -I/opt/hdf5/include /opt/toolchain/check.f90 -o check \
     -L/opt/hdf5/lib -lhdf5_fortran -lhdf5_f90cstub -lhdf5 -lz -ldl -lm && mpirun -np 2 ./check'
docker run --rm -e FPM=0.13.0 ghcr.io/szaghi/fortran-toolchains:gnu-16.2 /opt/toolchain/check-versions.sh FPM

# the environment contract in an image; the drift-policy tests, under bash 5 and macOS's bash 3.2
docker run --rm -v "$PWD:/repo:ro" -w /repo ghcr.io/szaghi/fortran-toolchains:gnu-16.2 common/check-contract.sh --mpi
bash tests/check-versions.sh
docker run --rm -v "$PWD:/r" -w /r bash:3.2 bash tests/check-versions.sh

# the release tarball with bundled dependencies, and the one-line installer of a release (fortran-toolchains#3)
bash tests/release-tarball.sh     # tests/fixture-deps: PENF bundled, no .git, offline CMake build in gnu-16.2
bash tests/install-check.sh       # its installer, every build, in ubuntu:24.04 set up by setup/linux-bare.sh

# the linux-bare compiler: GCC built from the signature-checked GNU release in one fresh ubuntu:24.04 (~20 min on 16
# cores), installed in another with Launchpad unreachable; a wrong sha256 and no pin refused. Publishing it: the GCC
# workflow (by hand), then its three pin lines into setup/linux-bare-gcc.env. A new GCC pin needs the source's three
# lines there anew (version, the signer's fingerprint from `gpgv`, the tarball's sha256)
bash tests/linux-bare-gcc.sh [OUT]

# reproduce a project's CI failure inside the image
docker run --rm -it -v $PWD:/work -w /work ghcr.io/szaghi/fortran-toolchains:gnu-16.2 bash

# a reusable workflow locally: act >= 0.2.40 (reusable workflows, GITHUB_OUTPUT; 0.2.97 works; ~/.bin/act is 0.2.28),
# on a throwaway git repository of the tree (see Gotchas), the Linux jobs only; Docker 29 refuses act's API 1.41
DOCKER_API_VERSION=1.44 act workflow_dispatch -W .github/workflows/selftest.yml -j matrix -P ubuntu-24.04=catthehacker/ubuntu:act-24.04 --pull=false

# release the workflows (owner): tag vX.Y.Z, move v1; refuses unless Build, Contract, Selftest and Site are green for HEAD
scripts/release.sh 1.0.0 [--push]

# the documentation site (VitePress, docs/; #7): build (a dead link fails it), or serve it with live reload; both run
# docs/scripts/reference.mjs first (npm run docs:ref): the workflow, action, pin and tag pages, generated, gitignored
cd docs && npm ci && npm run docs:build            # docs/.vitepress/dist
cd docs && npm run docs:dev

# CI status
gh run list -L 5
```

There is no other test suite: the build-time checks are the tests, and real consumers are the integration check (a
project's CI test step, `fobis fetch` + `FoBiS.py rule --ex makecoverage-analysis`, run in the image on a scratch clone,
never in the project's own tree: the container writes as root).

## Architecture

- **Shared recipes in `common/`, vendor specifics in the Dockerfiles.** `install-tools.sh` (CMake; ninja, Node, fpm,
  ShellCheck, fish, PowerShell: upstream release binaries, checksums where published), `install-base.sh` (distribution
  packages per flavour, Debian or Ubuntu; the system `safe.directory`), `install-venv.sh` (pinned FoBiS, ford, formal,
  numpy, h5py), `build-hdf5.sh <mpicc> <mpifort>` (HDF5 parallel, Fortran, HL, **static only**, `-fPIC`, deflate on,
  szip off), `check-versions.sh`, `check-image.sh`, `check.f90`. A Dockerfile has download stages (`cmake` alone, so
  a tool bump never rebuilds HDF5; `tools`), a compiler stage, a `build` stage (HDF5, and in `gnu` Open MPI first),
  and the public flavours: `lite` (compiler + tools + venv), `full` (+ MPI development, HDF5, FFTW, LZ4, LZMA), `gui`
  (+ X11/Wayland headers, Xvfb, Mesa).
- **Bases.** `gnu` builds on the official `gcc:<ver>` (Debian) and compiles Open MPI. `amd` builds on `ubuntu:$UBUNTU` from AMD's AFAR
  drop (a 11.7 GB tarball, md5 `AFAR_MD5`, in a BuildKit cache mount so a local rebuild does not download it again; CI
  starts with an empty mount), extracted and trimmed by `amd/afar-trim.sh` (27.6 → 1.2 GB: the LLVM toolchain and the
  HIP runtime OpenMP offload links), C side amdclang, binutils installed explicitly (nothing else pulls it in; Open
  MPI's configure needs `nm`), Open MPI compiled with amdflang; `amd/check-amd.sh` checks OpenMP host and offload
  (gfx942, host fallback), C++ and a static library at build time. `nvhpc` and `oneapi` build on
  `ubuntu:$UBUNTU` (the WSL box's distribution) and install the SDK from the vendor's apt repository at the exact WSL
  version (`apt-cache madison` resolves `<ver>-<build>`: a bare package name would take a newer patch release). The
  SDK environment their `vars.sh`/modulefile would set is written as `ENV` (no CI step sources anything). `nvhpc`'s SDK
  is trimmed in its install layer (15 → 7.6 GB: profilers, examples, NCCL, NVSHMEM, CUDA `compat`, `*_static.a` math
  libraries); its apt package also pulls Ubuntu's gfortran 13 (a dependency), which the image does not use.
  `nvhpc-ng` is `nvhpc`'s recipe (keep the two Dockerfiles in step) on NVIDIA's `ngbeta` apt repository, pins
  `NVHPC_NG`/`CUDA_NG` (on WSL: `/opt/nvidia/hpc_sdk/Linux_x86_64/<ver>ng-beta`), id `linux-nvhpc-ng`, family `nvf`. Its
  `.mod` files and runtime are not `nvhpc`'s; `-acc=multicore`/`-acc=host` warn and drop the directives (serial program).
  `lfortran` builds on `ubuntu:$UBUNTU`: LFortran's main at `LFORTRAN_COMMIT`, built as upstream's own Dockerfile
  builds it: pixi (`PIXI`, sha256-checked) installs the commit's `pixi.toml` environment `llvm$LFORTRAN_LLVM` from
  `lfortran/pixi.lock` (`--locked`; written by `lfortran/lock.sh`, rerun it when `LFORTRAN_COMMIT` or `PIXI` moves:
  LFortran ships no lockfile, and solving the whole workspace per build hit emscripten-forge's HTTP 429 on Build,
  2026-12-08), Release, libstdc++/libgcc static, into `/opt/lfortran` (needs only Ubuntu's C libraries; the
  environment listed in `pixi-env.txt`).
  The source is a blobless git clone because the version is `git describe --tags`; `core.abbrev=9` makes it exactly
  the `LFORTRAN` pin (a mismatch fails the build). One RUN, so the `mode=max` layer cache holds no pixi env. The
  linker is Ubuntu's gcc (`LFORTRAN_LINKER=gcc`): the build ships no clang. WSL runs `/opt/lfortran` copied out of
  the image (`~/.local/opt/lfortran/<LFORTRAN>`, Lmod `lfortran/<LFORTRAN>`). `lfortran/check-lfortran.sh` checks `-J`, `--cpp`, `bind(C)`, OpenMP (since 0.71 `--openmp` links
  `-lomp`; the image ships conda's libomp in `/opt/lfortran/lib`, found by lfortran itself, and the check asserts no
  libgomp is loaded; also without the optional `end parallel do`, which 0.69.0 broke) and
  `-lz` at build time.
- **Versions are build arguments, from `versions.env` only.** `scripts/build.sh` passes them (locally and in CI); no
  ARG has a default, so a build without them fails instead of using a stale version. The build context is the repository
  root (`.dockerignore` sends only `common/`: the Dockerfiles copy nothing else; `-f <vendor>/Dockerfile`).
- **The checks are `RUN`s in the Dockerfile**, not CI steps: `common/check-versions.sh` (every component at its pin) in
  every flavour; `common/check-image.sh`: `check.f90` built by the image's MPI Fortran wrapper (`mpifort`, `mpiifx`)
  and run on 2 ranks (`use mpi`, a collective parallel-HDF5 write read back, the deflate filter), an `mpi_f08`
  `MPI_Allreduce` (not in lfortran: `--no-mpi-f08`) and the LZ4/LZMA link in `full`; Xvfb + `glxinfo` showing llvmpipe in `gui`; `git` on a repo owned by uid 1001. A failing check fails the
  build, so `build-push-action` never pushes a broken image.
- **A vendor without `full`** (none today; lfortran was until #5 2.2): `scripts/plan.sh` resolves its id to `lite`
  (`--display` exits 2: no `gui`), Contract checks it without `--mpi`, `build.yml` must exclude its missing stages.
  Adding `full` moves every caller with no workflow change; drop the `build.yml` exclusion then.
- **LFortran's MPI** (#5 D7, `lfortran/Dockerfile` `build`): Open MPI static, `--enable-mpi-fortran=usempi` (5.0 builds
  `mpi_f08` only with an ignore-TKR extension; LFortran has none), no configure cache override (a forced
  `type(*), dimension(..)` passes descriptors to C that reads buffers: the wrong results #5 first blamed on LFortran),
  `--with-wrapper-fcflags=--implicit-interface` (the choice-buffer routines have no interface).
  `lfortran/ompi-sentinels.sh` gives the nine sentinel COMMON blocks `BIND(C)` labels (LFortran's private COMMON
  names, lfortran/lfortran#18537), else `MPI_IN_PLACE`/`MPI_STATUS_IGNORE` go unrecognised; `check-lfortran.sh --mpi`
  checks their values. HDF5: the shared `build-hdf5.sh`, unchanged. The contract's `--mpi` and `check.f90` use
  `use mpi` for every image (D8).
- **The environment contract** (`common/check-contract.sh`; table on the site, `docs/reference/contract.md`): `FC CC CXX TOOLCHAIN TOOLCHAIN_OS
  TOOLCHAIN_FAMILY`, with MPI `MPIFC MPIRUN HDF5_ROOT`, and fobis, fpm, python3 >= 3.11, cmake, ninja, pkg-config, cpp
  on `PATH`. The images set it as `ENV` (`TOOLCHAIN` comes from `scripts/build.sh`, which owns the tag and id format) and
  check it at build time; the setup actions export it through `$GITHUB_ENV`/`$GITHUB_PATH` and check it last.
- **Setup actions** (`.github/actions/setup-{macos,windows,linux-bare}`, for runners that cannot run a container):
  thin composite actions over `setup/macos.sh` (phases `tools` and `hdf5`, the HDF5 cache restored between
  them, keyed on the gfortran and Open MPI versions actually installed) and `setup/linux-bare.sh`; Windows is
  inline MSYS2. They read `versions.env` from `$GITHUB_ACTION_PATH/../../..` and check versions with
  `check-versions.sh --policy major`: Homebrew and MSYS2 are rolling, so a same-major drift warns, another major fails.
  The images use the default `exact` policy, and so does linux-bare for GCC: its compiler is built by this repository
  from the GNU release of the pin (`setup/linux-bare.sh build`, the GCC workflow, `setup/linux-bare-gcc.env`), at
  `/opt/gcc/bin/<GCC>`, its runtime registered with ldconfig. There is no PPA and no fallback: a third-party package
  source down (Launchpad, 2026-11-17) would otherwise fail every repository's first installer test.
- **Contract workflow** (`.github/workflows/contract.yml`): the published `full` images as job containers (their tags
  computed by `scripts/build.sh` from `versions.env`, never written in the workflow) and the three setups on their
  runners. Runs after a successful Build (images and setups), and on a push to the actions, `common/`, `setup/` or
  `versions.env` (the setups only: on a push the published images are the previous commit's, and every change of an
  image and of its check failed there until Build had published the new one; such a push triggers Build, hence the
  image check).
- **Pins check** (`scripts/check-pins.sh`): every `versions.env` and `setup/linux-bare-gcc.env` pin fetched where the
  recipes fetch it (the tools' URLs from `common/install-tools.sh --urls`, the sources, Docker Hub tags, PyPI, the
  vendors' apt indexes), nothing downloaded, ~15 s; the first job of Build, Contract and Selftest (the others need
  it) and run by `scripts/wsl-versions.sh --write`. Run it before pushing a pin change. A fixed asset name made every
  job fail on fpm 0.14.0 (2026-12-02: `gcc-14`, not `gcc-12`): `install-tools.sh` and `upstream-versions.py` find
  fpm's asset from the release.
- **Reusable workflows** (`workflow_call`: `test`, `matrix`, `generated`, `fpm`, `docs`, `release`, `install`; the site's
  reference has a page per workflow, generated from its file): a `plan` job
  resolves version-less toolchain ids (`linux-gnu`, `macos-gnu`, ...) through `scripts/plan.sh` (images from
  `scripts/build.sh --tag`), then the work runs in the image as a job container, or through a setup action on macOS and
  Windows. They take this repository's scripts and actions from a checkout at `toolchains-ref` (default `v1`) into
  `.fortran-toolchains/`, used by local path: `uses:` takes no expressions, and pinning `@v1` inside a workflow would
  test the released actions instead of the commit. `toolchains-ref: ''` means the caller's checkout (this repository).
  The default `toolchains-repository` names this repository (a reusable workflow cannot know its own repository).
- **Selftest** (`.github/workflows/selftest.yml`) calls every reusable workflow on `tests/fixture` (a tiny FoBiS
  project with what each workflow drives) with `toolchains-ref: ''`: the gate of the workflows, on all toolchains.
  Like Contract it tests the images Build publishes: its `gate` job (`scripts/changes-build.sh`) defers a push that
  changes Build's paths to the run Build's completion starts (`workflow_run`, after a successful Build only); before,
  a push raced Build, testing the old images or failing on a new tag (lfortran full, 6fbd1bd: "manifest unknown"). Its
  `docs` job builds and checks the fixture's site without deploying it (`deploy: false`);
  `release` is a dry run (the fixture's v1.2.3 as an artifact); `install` installs PENF's latest release; `release-deps`
  is the dry-run release of `tests/fixture-deps` (a module using PENF: the dependency bundled) and `installer` installs
  that artifact through its one-line installer with fobis, fpm and cmake (GitHub only: act has no artifact server;
  `tests/install-check.sh` runs the same locally, `tests/release-tarball.sh` the bundling).
- **Site** (`.github/workflows/site.yml`): the toolchains' own documentation (`docs/`, VitePress, #7) built by the
  reusable `docs.yml` at this commit (`coverage: none`) and deployed to https://szaghi.github.io/fortran-toolchains/
  from `main`; its `check` job fetches the deployed home page. The only caller of `docs.yml`'s deploy path, hence in
  `release.sh`'s gate. `docs/brand/dogubako.py` writes the identity in `docs/public` (seeded: same bytes every run).
- **docs, release, install** keep the scaffold's split: `docs` runs on the caller's `workflow_run` of CI and takes the
  coverage from test's `coverage-docs` artifact; `install` is a second job of the caller's release workflow (a release
  published with `GITHUB_TOKEN` starts no workflow). A called workflow gets at most the permissions its caller grants
  (`docs`: contents/actions read, pages/id-token write; `release`: contents write), checked before any `if`, so even a
  `deploy: false` or `dry-run` call needs them, else the whole run fails at startup. act and actionlint do not model
  this check.
- **Release**: `v1` is a moving major tag; `scripts/release.sh X.Y.Z` tags and moves it once Build, Contract,
  Selftest and Site are green for HEAD: each one's newest run on a commit since its `push.paths` last changed (a push runs a
  path-filtered workflow only when its paths change, and on the push's head commit only). A breaking change of a
  workflow's inputs is a new major (`v2`) and a new default `toolchains-ref`.
- **CI (`.github/workflows/build.yml`)** builds and pushes one job per (vendor, flavour) on push to `main` (filtered by
  `paths`) or by `workflow_dispatch`. The layer cache is in the registry (`cache-<vendor>-<flavour>` tags): the GHA
  cache's 10 GB per repository cannot hold the NVIDIA SDK layer beside the others. A hosted `ubuntu-24.04` runner has
  145 GB on `/`, 86 GB free (measured 2026-11-13): no job needs to free disk, not even `nvhpc`'s (5 GB download, 15 GB
  installed before the trim). `REGISTRY` comes from `github.repository`.

## The consumer contract

The projects reference this repo through the reusable workflows only: FoBiS scaffold renders their workflows as thin
callers (`uses: szaghi/fortran-toolchains/.github/workflows/<name>.yml@v1`) from the `[scaffold]` section of each
project's `fobos`: `toolchain` (a version-less id, default `linux-gnu`; `toolchain_image` is deprecated and `fobis
scaffold status` flags it), `toolchain_packages`, `matrix*` (see `~/python/FoBiS/docs/cookbook/ecosystem.md`). The jobs
install nothing: the image **is** the environment. Anything the scaffold's workflows and scripts call must therefore be in the
image. Both post-release fixes in the git log came from this:

- **GNU awk**: `compute-coverage.sh` uses `match()` with an array argument; Debian ships only mawk.
- **`git config --system --add safe.directory '*'`**: `actions/checkout` marks the workspace safe only in a temporary
  `HOME`; without it every later `git` dies with "dubious ownership". The coverage pack step then failed silently, and
  `docs.yml` published a stale `coverage.json`.

Before you remove a package or tool from the image, grep the FoBiS scaffold templates and the consumers'
workflows (`grep -rl fortran-toolchains ~/fortran/*/.github/workflows`; about 18 repos) for its use. A project
installs what it alone needs through `toolchain_packages`, not through this image.

Environment that consumers rely on: `PATH` (venv, `/opt/tools/bin`, `/opt/cmake/bin`, `/opt/hdf5/bin`,
`/opt/openmpi/bin`), `HDF5_ROOT=/opt/hdf5` (HDF5's CMake package: `find_package(HDF5 CONFIG)` after the consumer finds MPI, ZLIB and
Threads, target `hdf5_fortran-static`; CMake's module-mode `find_package(HDF5)` does NOT find this parallel static
build, measured 2026-12-06, the site's cookbook), `PKG_CONFIG_PATH=/opt/hdf5/lib/pkgconfig` (fpm's `hdf5`
metapackage, with the MPI wrappers as fpm's compilers: the `.pc` has no MPI; the `.pc` files carry `Libs.private` in `Libs`, completed by `common/hdf5-static-pc.sh`, since fpm calls pkg-config without `--static`; oneapi prepends it to the SDK's), the static link line
`hdf5_fortran hdf5_f90cstub hdf5 z dl m`, `OMPI_ALLOW_RUN_AS_ROOT{,_CONFIRM}=1` (containers run as root), and
`PRTE_MCA_rmaps_default_mapping_policy=:oversubscribe` (`mpirun -np 4` on a 2-core runner).

## Adding or changing a toolchain

The procedures, step by step (bump a pin, a CI-only pin, a new vendor, local builds and gates, a release): the site's
[Maintaining](https://szaghi.github.io/fortran-toolchains/cookbook/maintaining). The rules:

- **Every component tracks the latest version installed on the WSL box** (newest `/opt/gcc/bin/<ver>`,
  `/opt/nvidia/hpc_sdk/Linux_x86_64/<ver>`, `/opt/intel/oneapi/compiler/latest`, the pipx/apt tools, …; Lmod-managed
  stacks, not the apt `/usr/bin/gfortran`). Read versions from the WSL box (`scripts/wsl-versions.sh --write`), never
  from a consumer's workflow. When CI needs a newer tool than WSL has, WSL is upgraded first. No image is kept for an
  old version: repos still on older ones get ported. MPI and HDF5 match the workstation build (ADAM's HDF5 commit);
  the only intended difference is HDF5's deflate filter. The rule maps what *is* on WSL; it is not tight: a component
  CI needs and WSL does not have is pinned **CI-only** (`ci_only` in `scripts/wsl-versions.sh`, listed, never checked
  nor rewritten; a comment in `versions.env` says why). So far: the `amd` image's AFAR drop (owner, #4 D2) and the
  `lfortran` image's LFortran (a main commit, its LLVM and the pixi that builds it; owner, #5 D3);
  `upstream-versions.py` compares LFortran's pin with the `git describe` of its main's head. Do not install a CI-only component on WSL to satisfy
  the rule.
- A new pin: a line in `versions.env`, a probe in `scripts/wsl-versions.sh` and in `common/check-versions.sh`, an `ARG`
  in the stage that uses it, its name in that flavour's `check-versions.sh` call.
- A new vendor: a directory with its `Dockerfile` (reusing `common/`), a version rule in `scripts/build.sh`
  (`case $vendor`: the version its tag carries), and an entry in the `matrix.vendor` **and** the `paths` filter of
  `build.yml` (without it a push to the directory does not trigger a build).
- Any change to `build.yml`, `versions.env`, `common/` or `scripts/build.sh` rebuilds every image in the matrix.
- Projects move to a new toolchain by changing `toolchain` in each `fobos` `[scaffold]`, then `fobis scaffold sync`
  (the ids carry no version: a version bump here needs no sync).

## Gotchas

- **Scripts a setup action runs must work in bash 3.2 and MSYS2** (macOS's `/bin/bash`; Windows): no associative
  arrays, `${var,,}`, `find -printf`, `readarray`; `shasum -a 256` on macOS (no `sha256sum`); `cygpath -u` turns the
  Windows `$GITHUB_ACTION_PATH` into a path MSYS2's bash reads. Test with `docker run bash:3.2`.
- The macOS and Windows setups cannot be run locally: `setup/macos.sh` can be driven on Linux with a stub `brew`
  and `gfortran-16` pointing at a real gfortran (WSL's gcc 16.2 and Open MPI 5.0.11 stand in for Homebrew's), and
  `setup/linux-bare.sh` runs as-is in a plain `ubuntu:24.04` container.
- **act and `actions/checkout`**: act checks out the local tree only for a checkout without `ref`; any `ref:`, even an
  empty expression, makes it fetch from GitHub (a commit never pushed: "not our ref"). A ref-dependent checkout is a
  separate step under an `if`. act's runner image has no `gh`: the workflows call the REST API with curl.
- **act and reusable workflows**: run act on a throwaway repository holding the tree (`git init`, one commit with
  `-c commit.gpgsign=false`, `origin` set to the GitHub URL): in a git worktree `.git` points outside the container (a
  workflow's `git` fails), and without `origin` act takes `github.repository` as `nektos/act`. act's artifact server
  rejects `upload-artifact` v7 (`unknown field "mime_type"`): artifacts are gated on the runners only.
- Editing `common/install-tools.sh` invalidates the `cmake` stage, hence every HDF5 build (a few minutes per vendor).

- **nvc/nvfortran target the build machine's CPU by default (`-tp host`)**: anything the nvhpc image compiles (HDF5) gets
  `HDF5_ARCH_FLAGS=-tp=px`, or it dies with SIGILL on a runner with an older CPU than Build's. The build-time checks
  cannot see it (they run on the build machine); Contract can (2026-11-14: a rebuilt nvhpc HDF5 on an AVX-512 runner).
- **install.yml has two paths until every project has released with the one-line installer** (FoBiS#217): interface 2
  (`install.sh --version`) through `scripts/install-check.sh`, else the older `--download wget` steps (Selftest's PENF
  v2.0.2 install still takes them). Remove the old path once no caller's latest release ships the old script (#3 step 6).
  `release.yml` bundles the fobos dependencies (`bundle-dependencies: true`): a project's CMake/make build must read them
  from its `deps_dir` (as FiNeR's `add_subdirectory(src/third_party/...)`).
  `install-check.sh` checks the libraries and module directories the PROJECT installed (in the prefix): a `-l` or `-I`
  outside it is a need the project declares (FoBiS `[installer] link`/`requires`: `-lstdc++`, HDF5) and is only
  listed; `PKG_CONFIG_PATH` is extended, not replaced, so a required package's `.pc` is found.
- **Never edit a script while a background job runs it**: bash reads scripts incrementally, and the running process
  resumes at its old byte offset in the new file (a `syntax error near unexpected token` that is not in the file).
- **Tags are mutable.** All consumers track the floating `:gnu-16.2`, so a push reaches every project's next CI run.
  A second build on the same day overwrites the date tag.
- **Every download retries** (`--retry 5 --retry-all-errors`; `install-tools.sh` wraps `curl`): GitHub's release CDN
  fails transiently (HTTP 618 failed two amd Build jobs on 2026-12-01). A new `curl` in a recipe takes the same flags.
- **Upstream checksum files are not uniform**: PowerShell's `hashes.sha256` is UTF-16LE with CRLF (`iconv` first);
  ninja, ShellCheck and fish publish none.
- h5py's wheel bundles its own serial HDF5 (2.0.0 with h5py 3.16.0), distinct from `/opt/hdf5`; the file format is
  compatible, the library is not the image's.
