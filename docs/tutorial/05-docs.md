# 5. Docs and the coverage badge

The project's documentation is a VitePress site in `docs/`, its API pages written by `formal`. A workflow of its own
builds it after CI and deploys it to GitHub Pages:

<<< @/tutorial/workflows/docs.yml{yaml}

## When it runs

`workflow_run` starts it when the CI workflow completes; [`docs`](/reference/workflows/docs) builds nothing when that
run failed, or when it ran for a fork's pull request. It checks out the commit CI tested, not the branch's head when the
docs job starts.

It deploys only the default branch's commit: a pull request's run builds and checks the site, and deploys nothing.
`workflow_dispatch` lets you run it by hand; then it runs the coverage itself.

## The build

In the `linux-gnu` image, which has Node, formal and the coverage tools:

```bash
cd docs && npm install --no-audit --no-fund && npm run docs:build
```

The project's `docs/package.json` runs formal first through `predocs:build`:

<<< @/../tests/fixture/docs/package.json{json}

## The coverage badge

The badge's number comes from the `coverage-docs` artifact the `test` job packed (chapter 3): the triggering CI run's
artifact, else this run's, else the coverage command runs here. The workflow rewrites `docs/public/coverage.json` as a
[shields.io endpoint](https://shields.io/badges/endpoint-badge), served with the site, so a README shows the badge with

```markdown
![coverage](https://img.shields.io/endpoint?url=https://<owner>.github.io/<project>/coverage.json)
```

The badge is bright green from 90 %, green from 80 %, yellow-green from 70 %, yellow from 60 %, red below.

## The permissions

The four permissions are needed even when nothing deploys: GitHub checks what the called workflow's jobs request
against the caller's grant when the run starts, before any `if` is evaluated, and fails the whole run when a grant is
missing. `actions: read` lets the workflow download the CI run's artifact. The `pages` concurrency group lets one
deployment finish before the next starts.

Next: [release and install](./06-release).
