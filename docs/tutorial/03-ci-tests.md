# 3. Tests in CI

The project's CI is a workflow of a few jobs, each a call of a reusable workflow of this repository. This is the whole
of it; this chapter explains the first two jobs, the next chapter the other two.

<<< @/tutorial/workflows/ci.yml{yaml}

## The `test` job

[`test`](/reference/workflows/test) runs in the `linux-gnu` image. It fetches the project's dependencies with
`FoBiS.py fetch` when the checkout has a `.deps_config.ini` (the record of the fobos dependencies the projects commit),
then runs the coverage command, by default the fobos rule `makecoverage-analysis`: the
tests built with coverage and run, then the coverage computed.

<<< @/tutorial/outputs/coverage.txt{console}

The job reports the percentage as its output `coverage` and in the run's summary. On a push to the default branch
(`pack-coverage: default-branch`, the default; `always` and `never` too) it packs the coverage outputs under `docs/` as
the artifact `coverage-docs`: the docs workflow takes the badge from it (chapter 5), and runs the coverage itself when
there is none. The packing fails when
there is nothing to pack, so the docs never publish a stale coverage.

Another toolchain or command is an input:

```yaml
  test:
    uses: szaghi/fortran-toolchains/.github/workflows/test.yml@v1
    with:
      toolchain: linux-nvhpc
      command: FoBiS.py rule --ex makecoverage-analysis
```

## The `docs-examples` job

The documentation shows outputs of the examples, committed in `docs/examples`. [`generated`](/reference/workflows/generated)
runs the command that regenerates them, in an image, and fails with the diff when anything under the paths changed or
appeared: an example whose output changed without its committed copy fails CI.

<<< @/../tests/fixture/scripts/docs_examples.sh{bash}

The same pattern checks any committed output: doctests, generated sources, tables.

## What the caller grants

The workflow grants `contents: read`, all these jobs need. A called workflow never gets more than its caller grants.

Next: [every compiler](./04-compilers).
