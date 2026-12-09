# Maintaining the toolchains

Procedures for the maintainer of this repository: version bumps, a new vendor, local builds and gates, a release of the
workflows. The rules behind them are in [Versions](/reference/versions) and in the repository's `CLAUDE.md`.

## Bump a version

Every pin follows the WSL development box: upgrade WSL first, then let the pins follow.

1. See what is newer upstream than WSL:

   ```bash
   scripts/upstream-versions.py
   ```

2. Install the newer component on WSL, where it is installed today (the plan first, then `--yes` runs it):

   ```bash
   scripts/upstream-versions.py --install fpm          # or NAME=VERSION, or all
   scripts/upstream-versions.py --install fpm --yes
   ```

3. Rewrite `versions.env` from WSL; it runs `scripts/check-pins.sh`, which checks that every pin can be fetched where the
   images fetch it:

   ```bash
   scripts/wsl-versions.sh --write
   ```

4. Build the images the pin touches locally, at least one (see below), and push. A change of `versions.env` rebuilds
   every image in *Build*, then *Contract* checks the published images.

A tool whose release asset changes name breaks every image at once (fpm 0.14.0 renamed its asset): `check-pins.sh` is
the first job of Build, Contract and Selftest, so such a pin fails in seconds.

## Pin a component only CI has

A component CI needs and WSL does not have (the AFAR drop of `amd`, LFortran) is pinned CI-only:

1. its lines in `versions.env`, with a comment saying why it is CI-only;
2. its names in `ci_only` in `scripts/wsl-versions.sh` (listed, never checked nor rewritten);
3. its URL in `scripts/check-pins.sh`, and, when it has an upstream to compare with, its source in
   `scripts/upstream-versions.py` (`CI_ONLY`).
4. what its build resolves at build time, locked in the repository: LFortran's pixi environment is
   `lfortran/pixi.lock`, written by `lfortran/lock.sh` (rerun it with every `LFORTRAN_COMMIT` or `PIXI` bump; the
   build installs with `--locked` and refuses a lock that no longer satisfies the commit's `pixi.toml`).

Moving LFortran to another commit of its main is one command, `lfortran/bump.sh [<commit>]` (default: main's head):
it writes `LFORTRAN_COMMIT` and `LFORTRAN` (the commit's `git describe --tags` at 9 hex digits, computed as the build
computes it) into `versions.env`, rewrites `lfortran/pixi.lock` and runs `scripts/check-pins.sh`. Then build `lfortran`
`full` and `gui` locally (every check runs in the build), commit `versions.env` and `lfortran/pixi.lock`, and copy
`/opt/lfortran` out of the checked image for WSL:

```bash
v=$(sed -n 's/^LFORTRAN=//p' versions.env)
cid=$(docker create local:lfortran-0.69)               # the full image just built and checked
docker cp "$cid":/opt/lfortran ~/.local/opt/lfortran/$v && docker rm "$cid"
# then an Lmod file ~/.modules/lfortran/$v.lua, a copy of the previous one with the version and commit replaced
```

Never install a CI-only component on WSL to satisfy the rule.

## Add a pin

A new component: a line in `versions.env`; a probe in `scripts/wsl-versions.sh` (unless CI-only) and in
`common/check-versions.sh`; an `ARG` in the Dockerfile stage that uses it; its name in that flavour's
`check-versions.sh` call; its test case in `tests/check-versions.sh` (run under bash 5 and 3.2).

## Add a vendor

The `lfortran` image (#5) is the worked example.

1. A directory `<vendor>/` with its `Dockerfile`, reusing `common/` (`install-base.sh`, `install-tools.sh`,
   `install-venv.sh`, `build-hdf5.sh`, the checks); its own scripts beside it, allowed by `.dockerignore`
   (`!lfortran/*.sh`, `!lfortran/pixi.lock`).
2. The flavours as stages: `lite`, `full`, `gui`. A vendor without some of them is possible: `scripts/plan.sh`
   resolves its id to `lite` when there is no `full` and fails `--display` when there is no `gui`.
3. The version its tag carries, a `case` in `scripts/build.sh`.
4. In `.github/workflows/build.yml`: the vendor in `matrix.vendor`, the directory in the `paths` filter (without it a
   push to the directory builds nothing), and an `exclude` for each stage it does not have.
5. In the contract: the family in `common/check-contract.sh`, the image's `ENV` (`FC`, `CC`, `CXX`, `TOOLCHAIN`,
   `TOOLCHAIN_OS`, `TOOLCHAIN_FAMILY`, and the MPI ones with `full`).
6. Selftest: the id in the `matrix` job's toolchains, and a fobos mode `tests-<family>` in `tests/fixture/fobos`.
7. The id in the descriptions of the reusable workflows' `toolchain(s)` inputs; the reference pages generated from
   them follow.

Build it locally with its checks, then push: Build, Contract and Selftest are its gate on GitHub. Contract and
Selftest test the images Build publishes: on a push that changes what Build builds they wait for Build's completion.

## Build and check an image locally

```bash
REGISTRY=local scripts/build.sh gnu lite                  # tags local:gnu-<ver>-lite; the checks run while it builds
scripts/build.sh gnu full --build-arg JOBS=16             # the full image, 16 parallel jobs
docker run --rm -v "$PWD:/repo:ro" -w /repo "$(scripts/build.sh gnu full --tag)" common/check-contract.sh --mpi
```

A failing check fails the build, so an image that builds is one CI would publish. Editing `common/install-tools.sh`
invalidates every vendor's `cmake` stage, hence every HDF5 build.

## Run Selftest's jobs locally

act 0.2.40 or newer, on a throwaway git repository of the tree (`git init`, one commit, `origin` set to the GitHub URL):

```bash
act workflow_dispatch -W .github/workflows/selftest.yml -j matrix -P ubuntu-24.04=catthehacker/ubuntu:act-24.04 --pull=false
```

The jobs that pass artifacts (test, docs, release) run their uploads only on GitHub: act's artifact server rejects
`upload-artifact` v7. Neither act nor actionlint checks the permissions a called workflow requests against its
caller's grant.

## Check the documentation

```bash
cd docs && npm ci && npm run docs:build       # the reference pages regenerated, the callers checked, dead links fail
docs/tutorial/outputs.sh --check              # every output the tutorial and the cookbook show, rerun in the images
```

After a version bump `outputs.sh --check` reports the outputs that changed (a compiler's version line): run
`docs/tutorial/outputs.sh` to rewrite them, and commit them with the bump.

## Release the workflows

```bash
scripts/release.sh 1.5.0 --push
```

It tags `v1.5.0` and moves `v1`, once *Build*, *Contract*, *Selftest* and *Site* are green for `HEAD`. A breaking change
of a workflow's inputs is a new major (`v2`), with a new default `toolchains-ref`.
