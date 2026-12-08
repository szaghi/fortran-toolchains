# Versions

`versions.env` holds every version: the compilers, the MPIs, HDF5, the tools. It is the single source the images, the
setups and the reference pages are built from ([Pins](/reference/pins)).

## The rule: the versions of the development machine

Each pin is the latest version installed on the WSL development box (Lmod-managed stacks such as
`/opt/gcc/bin/<ver>`, the NVIDIA and Intel SDKs, the pipx and apt tools; not the distribution's own `gfortran`). The
images reproduce that machine, with one intended difference: HDF5 has the deflate filter. When CI needs a newer tool
than WSL has, WSL is upgraded first and the images follow. No image is kept for an old version: projects still on an
older one are ported.

```bash
scripts/wsl-versions.sh            # versions.env against WSL: exit 1 on any drift
scripts/wsl-versions.sh --write    # rewrite versions.env from WSL, then run scripts/check-pins.sh
```

## CI-only pins

A component that CI needs and WSL does not have is pinned **CI-only**: listed in `ci_only` in
`scripts/wsl-versions.sh`, never checked against WSL nor rewritten, with a comment in `versions.env` saying why. So
far: the AFAR drop of the `amd` image (`AFAR`, `AFAR_BUILD`, `AFAR_MD5`), and the LFortran of the `lfortran` image
(`LFORTRAN`, the `git describe` of `LFORTRAN_COMMIT`, a commit of LFortran's main; `LFORTRAN_LLVM`; `PIXI`, which
builds it, from the environment locked in `lfortran/pixi.lock`: rerun `lfortran/lock.sh` when `LFORTRAN_COMMIT` or
`PIXI` changes, or the build refuses the stale lock). The [Pins](/reference/pins) page
marks them. A CI-only component is never installed on WSL to satisfy the rule.

## Every pin can be fetched

```bash
scripts/check-pins.sh
```

checks that every pin of `versions.env` and `setup/linux-bare-gcc.env` can be fetched where the recipes fetch it (the
tools' release URLs, the sources, Docker Hub tags, PyPI, the vendors' apt indexes), downloading nothing, in about 15
seconds. It is the first job of *Build*, *Contract* and *Selftest*: a pin that cannot be fetched fails there in seconds,
before anything is built. Run it before pushing a pin change.

## What is newer upstream

```bash
scripts/upstream-versions.py             # WSL's versions against the newest stable upstream release of each component
scripts/upstream-versions.py --json      # as a document
scripts/upstream-versions.py --strict    # exit 1 when anything is newer
```

It reads GNU's release directories, the GitHub releases and tags, NVIDIA's and Intel's apt repositories, PyPI,
nodejs.org and Ubuntu's LTS list, and compares each CI-only pin with an upstream (LFortran: the `git describe` of its main's head)
with it. `--install NAME[=VERSION]...` (or `--install all`) prints how each component would be installed on WSL, where
it is installed today: pipx, nvm, a release binary in `~/.local/bin`, apt, NVIDIA's `.deb`, or a source build of GCC and
Open MPI into `/opt` with its Lmod modulefile; `--yes` runs it. Ubuntu, zsh, ADAM's HDF5, numpy and h5py are never
installed by it. Then `scripts/wsl-versions.sh --write`.

The procedure for a version bump, step by step, is in the cookbook.
