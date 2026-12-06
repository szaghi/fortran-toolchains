# 2. A FoBiS project in the image

The project of this tutorial is the fixture: a library with one function, a test of it, an example, a documentation
site, a changelog. It is laid out as the FoBiS scaffold lays out a project.

```
fixture/
├── fobos                     # the FoBiS build modes and rules
├── fpm.toml                  # the same library for fpm
├── src/lib/fixture.F90       # the library
├── src/tests/                # the tests FoBiS builds (fixture_test_sum.f90)
├── src/examples/             # the examples the docs show
├── test/                     # the tests fpm builds
├── scripts/                  # run_tests.sh, ci/matrix.sh, docs_examples.sh, compute-coverage.sh, install.sh
├── docs/                     # the VitePress site
└── CHANGELOG.md
```

## The library and its test

<<< @/../tests/fixture/src/lib/fixture.F90{fortran}

<<< @/../tests/fixture/src/tests/fixture_test_sum.f90{fortran}

## The fobos

One mode per compiler family (`tests-gnu`, `tests-nvf`, `tests-intel`, `tests-amd`, `tests-lfortran`), a coverage mode,
an examples mode, and two rules: `makecoverage` builds the tests with coverage and runs them, `makecoverage-analysis`
also writes the coverage percentage for the docs' badge.

<<< @/../tests/fixture/fobos{ini}

The modes' names end with the family a toolchain exports as `TOOLCHAIN_FAMILY`: a script picks its mode with
`--mode tests-$TOOLCHAIN_FAMILY` (chapter 4).

## Build and test

Run in the image (`$image`, [chapter 1](./01-image)), on a copy of the project:

```bash
docker run --rm -v "$PWD:/src:ro" "$image" \
  bash -c 'cp -r /src /w && cd /w && fobis build --mode tests-gnu && bash scripts/run_tests.sh'
```

<<< @/tutorial/outputs/fobis-build.txt{console}

`scripts/run_tests.sh` runs every test program FoBiS built and fails if one fails:

<<< @/../tests/fixture/scripts/run_tests.sh{bash}

The project is copied first because the container runs as root: a build in the mounted tree would leave root-owned
files in it.

## With fpm

The same library builds with fpm, which the image also carries:

<<< @/tutorial/outputs/fpm-test.txt{console}

Next: [tests in CI](./03-ci-tests).
