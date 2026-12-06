# The tutorial

The tutorial takes one small Fortran project from a container image on your machine to CI on every compiler, a
documentation site and a release. The project is `tests/fixture` of this repository, the project Selftest runs every
reusable workflow on: what the tutorial shows is what CI runs, file for file.

Every file shown is included from the repository, and every output shown is the real output of its command, produced
by [`docs/tutorial/outputs.sh`](https://github.com/szaghi/fortran-toolchains/blob/main/docs/tutorial/outputs.sh) in the
published images, and checked again by hand (`outputs.sh --check`) after an image changes. The workflows a project would write are in
[`docs/tutorial/workflows`](https://github.com/szaghi/fortran-toolchains/tree/main/docs/tutorial/workflows), checked
against the inputs of the workflows they call at every build of this site.

| Chapter | You learn |
|---|---|
| [1. The image is the environment](./01-image) | pull an image, the compiler and the MPI and HDF5 built by it, the environment contract |
| [2. A FoBiS project in the image](./02-project) | the fixture's layout, its fobos modes, building and testing with FoBiS and fpm in the image |
| [3. Tests in CI](./03-ci-tests) | the `test` workflow, the coverage, the `generated` workflow for committed outputs |
| [4. Every compiler](./04-compilers) | the `matrix` workflow, one fobos mode per compiler family, macOS and Windows, `fpm` |
| [5. Docs and the coverage badge](./05-docs) | the `docs` workflow after CI, the badge, the permissions |
| [6. Release and install](./06-release) | the `release` workflow, the changelog as notes, bundled dependencies, the `install` workflow |
| [7. When CI fails](./07-failures) | reproduce a failed job in its image; run a reusable workflow with act |

```mermaid
flowchart LR
  c1[1 image] --> c2[2 project] --> c3[3 tests in CI] --> c4[4 every compiler] --> c5[5 docs] --> c6[6 release] --> c7[7 failures]
```

You need docker to follow chapters 1, 2 and 7 on your machine, and a GitHub repository for 3 to 6.
