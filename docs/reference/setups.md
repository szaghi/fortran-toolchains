<script setup>
import { data as v } from './versions.data.mts'
</script>

# Setups: macOS, Windows, a fresh Linux runner

GitHub runs containers on Linux runners only. The other platforms, and the jobs that must test a fresh machine rather
than an image, get a composite action of this repository instead. Each one installs the toolchain, exports the
[environment contract](/reference/contract) through `$GITHUB_ENV` and `$GITHUB_PATH`, and checks it last.

```yaml
- uses: szaghi/fortran-toolchains/.github/actions/setup-macos@v1        # macos-15; with: {flavour: full} adds Open MPI, HDF5
- uses: szaghi/fortran-toolchains/.github/actions/setup-windows@v1      # windows-latest; steps then use shell: msys2 {0}
- uses: szaghi/fortran-toolchains/.github/actions/setup-linux-bare@v1   # a fresh ubuntu-24.04 (installer tests)
```

The [`matrix`](/reference/workflows/matrix) workflow calls the first two for the ids `macos-gnu` and `windows-gnu`; the
[`install`](/reference/workflows/install) workflow runs on `linux-bare`. Their inputs:
[`setup-macos`](/reference/actions/setup-macos), [`setup-windows`](/reference/actions/setup-windows),
[`setup-linux-bare`](/reference/actions/setup-linux-bare).

## macOS (`macos-gnu`)

Homebrew's gcc of the pin's major (gfortran {{ v.GCC.split('.')[0] }}: `FC=gfortran-{{ v.GCC.split('.')[0] }}`), fpm,
ninja, pkg-config; CMake {{ v.CMAKE }} and FoBiS {{ v.FOBIS }} at their pins. `CC` and `CXX` are Apple clang. With
`flavour: full`: Homebrew's Open MPI and HDF5 at the pinned commit, built from source and cached (the key carries the
gfortran and Open MPI versions actually installed).

## Windows (`windows-gnu`)

MSYS2 UCRT64 with gfortran, fpm, CMake, ninja, pkgconf and Python; FoBiS {{ v.FOBIS }} at its pin. `lite` only: no MPI,
no HDF5. The job's steps that use the toolchain run with `shell: msys2 {0}`.

## A fresh Linux runner (`linux-bare`)

gcc, g++ and gfortran at exactly {{ v.GCC }}, built by this repository from the GNU release (its signature and sha256
checked) and published as a release asset (`setup/linux-bare-gcc.env`, the *GCC* workflow), installed at
`/opt/gcc/bin/{{ v.GCC }}` as on the development machine; CMake, ninja, fpm and FoBiS at their pins, from their
upstream releases and PyPI as in the images. There is no PPA and no fallback for the compiler: it comes from Ubuntu's
archive (its run-time libraries) and this repository's release only.

## Versions on rolling platforms

Homebrew and MSYS2 are rolling: they cannot install an exact version. A component within the major of its pin is
accepted with a warning annotation; another major fails the job (`check-versions.sh --policy major`). The images, and
linux-bare for GCC, use the exact policy.

## Scripts behind the actions

The actions are thin: `setup/macos.sh` (phases `tools` and `hdf5`, the HDF5 cache restored between them),
`setup/linux-bare.sh` (phases `repo`, `install`, and `build` for the GCC workflow); Windows is inline MSYS2. They read
`versions.env` from the action's own checkout and must run in bash 3.2 (macOS's `/bin/bash`) and MSYS2.
