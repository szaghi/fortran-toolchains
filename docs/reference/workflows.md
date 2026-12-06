# Reusable workflows

A project's CI is a few calls of this repository's workflows, pinned to the major tag `v1`. Each workflow has a page
generated from its file, with every input and output.

| Workflow | What it does |
|---|---|
| [`test`](/reference/workflows/test) | `FoBiS.py fetch` when the checkout has a `.deps_config.ini`, the coverage command (the scaffold's `makecoverage-analysis`), the coverage as an output and a job summary, the coverage outputs under `docs/` packed for the docs on a push to the default branch (`coverage-docs`; an empty list fails) |
| [`matrix`](/reference/workflows/matrix) | a project script on each toolchain: the Linux ones in the images, macOS and Windows through the setup actions; a display for GUI programs (Linux: the `-gui` image under Xvfb; Windows: Mesa llvmpipe) |
| [`generated`](/reference/workflows/generated) | the project's regeneration command in an image, then any change or new file under the paths fails with the diff (docs examples, doctests) |
| [`fpm`](/reference/workflows/fpm) | `fpm test`, `fpm build --profile release`, with `FPM_FC`, `FPM_CC`, `FPM_CXX` from the toolchain |
| [`docs`](/reference/workflows/docs) | the documentation site built in an image (`npm run docs:build`: formal through `predocs:build`, then VitePress) with the coverage badge from test's `coverage-docs` artifact (of the triggering run, else of this run, else the coverage command runs here); deployed to Pages from the default branch only |
| [`release`](/reference/workflows/release) | the tag's GitHub release: the tarball (with a fobos `[dependencies]`, the dependencies fetched and bundled, so CMake and make builds need neither FoBiS nor a network), the tag's `CHANGELOG.md` section as notes, the assets (`scripts/install.sh`, the one-line installer); `dry-run` uploads them as an artifact instead |
| [`install`](/reference/workflows/install) | a published release installed on a fresh runner (linux-bare) through its installer, with each build system the tarball carries |

Every workflow but `install` takes `working-directory` (the project inside the repository), and every one but `release`
takes `apt-packages`. A nightly run is a caller's `schedule` on any of them.

## A project's CI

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

## The documentation and the releases

They are workflows of their own, as in the FoBiS scaffold:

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

## Permissions

A called workflow gets at most the permissions its caller grants, and GitHub checks every job's request at startup,
before any `if`: `docs` needs the four above even with `deploy: false`, and `release` needs `contents: write` even with
`dry-run`. A smaller grant fails the whole run before it starts. The install job is the caller's own because a release
published with `GITHUB_TOKEN` starts no workflow.

How the workflows find their scripts and how they are released: [Toolchain ids and versioning](/reference/toolchains).
