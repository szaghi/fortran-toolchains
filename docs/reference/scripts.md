# Scripts

The repository's scripts, what each does and when to run it. All run from the repository root.

## `build.sh`

```bash
scripts/build.sh gnu full --build-arg JOBS=16    # build the gnu full image, tagged ghcr.io/szaghi/fortran-toolchains:gnu-<ver>
scripts/build.sh gnu lite                        # ...-lite; gui: ...-gui
REGISTRY=local scripts/build.sh gnu lite         # tag local:gnu-<ver>-lite instead
scripts/build.sh gnu full --tag                  # print the tag only
scripts/build.sh gnu full --build-args           # print the KEY=VALUE build arguments only
```

Builds one image: `docker build -f <vendor>/Dockerfile --target <flavour>` with every pin of `versions.env` as a build
argument (no `ARG` has a default, so a build without them fails instead of using a stale version) and the repository
root as context (`.dockerignore` sends only `common/` and the vendors' scripts). It owns the tag and the
`TOOLCHAIN` id format: the version a tag carries is a rule per vendor (`case $vendor`).

One Dockerfile per vendor (`gnu/`, `nvhpc/`, `nvhpc-ng/`, `oneapi/`, `amd/`, `lfortran/`), with download stages (`cmake` alone, so
a tool bump never rebuilds HDF5; `tools`), a compiler stage, a `build` stage (HDF5, and in `gnu` Open MPI first) and the
public flavours. The recipes the vendors share are the scripts of `common/`: `install-base.sh` (distribution packages
per flavour), `install-tools.sh` (CMake, ninja, Node, fpm, ShellCheck, fish, PowerShell: upstream release binaries,
checksums where published), `install-venv.sh` (FoBiS, ford, formal, numpy, h5py), `build-hdf5.sh`, and the checks
(`check-versions.sh`, `check-image.sh`, `check-contract.sh`, `check.f90`).

A cold `gnu` build takes about 5 minutes on 16 cores; `nvhpc` downloads 5 GB, `amd` 11.7 GB (kept in a BuildKit cache
mount, so a local rebuild does not download it again). The *Build* workflow builds and pushes every (vendor, flavour)
when a vendor directory, `common/`, `versions.env`, `scripts/build.sh` or the workflow changes on `main`, or on demand;
the layer cache is in the registry (`cache-<vendor>-<flavour>` tags).

## `plan.sh`

```bash
scripts/plan.sh [--display] TOOLCHAIN...
```

Resolves toolchain ids into the matrices of the `matrix` workflow, one line per runner kind (`linux=`, `macos=`,
`windows=`, GitHub Actions outputs). See [Toolchain ids](/reference/toolchains). Exit 2 on an unknown id, or with
`--display` for a vendor without `gui`.

## `wsl-versions.sh`, `check-pins.sh`, `upstream-versions.py`

The version rule and its checks: [Versions](/reference/versions).

## `release.sh`

```bash
scripts/release.sh 1.5.0            # check, tag locally, print the push commands
scripts/release.sh 1.5.0 --push     # check, tag, push v1.5.0 and move v1
```

Releases the reusable workflows, actions and scripts (owner only). It refuses unless `HEAD` is `main`, up to date with
`origin/main`, the tree clean, the version new, and *Build*, *Contract*, *Selftest* and *Site* green for `HEAD`: for each,
its newest run on a commit since its `push.paths` last changed (a push runs a path-filtered workflow only when its paths
change, and on the push's head commit only).

## The checks inside an image

```bash
docker run --rm "$(scripts/build.sh gnu full --tag)" bash -c 'cd /tmp \
  && mpifort -I/opt/hdf5/include /opt/toolchain/check.f90 -o check \
     -L/opt/hdf5/lib -lhdf5_fortran -lhdf5_f90cstub -lhdf5 -lz -ldl -lm && mpirun -np 2 ./check'
docker run --rm -e FPM=0.13.0 "$(scripts/build.sh gnu full --tag)" /opt/toolchain/check-versions.sh FPM   # a mismatch
```

The same commands the Dockerfiles run while building. `check-versions.sh` checks each named component against its pin
(the environment variable of the same name, the images' build arguments; or the line of `--pins FILE`); `--policy major` accepts a drift within the major (the setups).

## Tests of the scripts

```bash
bash tests/check-versions.sh                                       # the version-policy tests
docker run --rm -v "$PWD:/r" -w /r bash:3.2 bash tests/check-versions.sh   # under macOS's bash 3.2
bash tests/release-tarball.sh       # the release tarball with bundled dependencies (tests/fixture-deps)
bash tests/install-check.sh         # its one-line installer, every build, on a fresh ubuntu:24.04
bash tests/linux-bare-gcc.sh [OUT]  # the linux-bare compiler built from the GNU release (~20 min on 16 cores)
```

The images' build-time checks and Selftest are the rest of the test suite.
