# About

A tiny FoBiS library, the project `.github/workflows/selftest.yml` runs every reusable workflow of
[fortran-toolchains](https://github.com/szaghi/fortran-toolchains) on. This site is built and checked by the reusable
`docs` workflow, not deployed (that repository's Pages hold its own site): the API pages are written by `formal`
(`npm run docs:build` runs it first), the coverage badge's `coverage.json` by the `test` workflow's coverage run.

```mermaid
flowchart LR
  test[test: coverage] -->|coverage-docs| docs[docs: formal + VitePress] --> site[the site, checked]
```

The sum, computed by `src/examples/fixture_example_sum.f90`:

<<< ../examples/sum.txt
