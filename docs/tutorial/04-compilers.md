# 4. Every compiler

The `matrix` job of the [CI workflow](./03-ci-tests) runs one project script on every toolchain:

```yaml
  matrix:
    uses: szaghi/fortran-toolchains/.github/workflows/matrix.yml@v1
    with:
      toolchains: linux-gnu linux-nvhpc linux-oneapi linux-amd linux-lfortran macos-gnu windows-gnu
```

Each id names a vendor and a platform, never a version: the workflow resolves `linux-<vendor>` to that vendor's current
image, and runs `macos-gnu` and `windows-gnu` on runners of those platforms through their setup actions. A new compiler
version in this repository reaches the project at its next run, with no edit. What each id runs in:
[Image tags and toolchain ids](/reference/tags).

## One script for every toolchain

[`matrix`](/reference/workflows/matrix) runs `scripts/ci/matrix.sh` (the default of its `script` input) with bash in
the project's directory. The script reads only the [environment contract](/reference/contract), so it is the same on
every toolchain:

<<< @/../tests/fixture/scripts/ci/matrix.sh{bash}

`fobis build --mode tests-$TOOLCHAIN_FAMILY` picks the fobos mode of the toolchain's compiler family: `tests-gnu` with
gfortran, `tests-lfortran` with LFortran. In the gnu image:

<<< @/tutorial/outputs/matrix-gnu.txt{console}

and in the lfortran image (`ghcr.io/szaghi/fortran-toolchains:lfortran-…-lite`), the same script, the same project:

<<< @/tutorial/outputs/matrix-lfortran.txt{console}

LFortran adds style suggestions while it compiles. Its mode has flags of its own: LFortran preprocesses a `.F90` file
only with `--cpp`, and takes none of gfortran's checks (`-fcheck=all -std=f2018`).

```ini
# LFortran preprocesses a .F90 only with --cpp
[tests-lfortran]
template = common
compiler = lfortran
cflags   = -c --cpp -g
```

The script runs the same way on your machine (`bash scripts/ci/matrix.sh` inside any image) and on WSL with the
workstation's compilers, given the contract's variables (`FC`, `CC`, `TOOLCHAIN`, `TOOLCHAIN_OS`, `TOOLCHAIN_FAMILY`):
it reads nothing else.

## macOS and Windows

GitHub runs containers on Linux only. For `macos-gnu` and `windows-gnu`, the workflow installs the toolchain with the
[setup actions](/reference/setups): Homebrew's gfortran on macOS, MSYS2's on Windows, with the same tools at their pins,
exporting the same contract. The script does not change.

## Programs with a window

A program that opens a window, or needs OpenGL, runs with `display: true`: on Linux in the `-gui` image under Xvfb,
with Mesa's llvmpipe for OpenGL; on Windows with Mesa llvmpipe. Selftest runs the fixture's `scripts/ci/display.sh` so:

<<< @/../tests/fixture/scripts/ci/display.sh{bash}

`linux-lfortran` has no `-gui` image yet: its plan fails with `display: true`.

## fpm

The `fpm` job runs `fpm test` and `fpm build --profile release` in the `linux-gnu` image, with `FPM_FC`, `FPM_CC` and
`FPM_CXX` from the toolchain; `toolchain: linux-oneapi` runs them with ifx. Its inputs:
[`fpm`](/reference/workflows/fpm).

Next: [docs and the coverage badge](./05-docs).
