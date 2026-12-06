# 7. When CI fails

A failed job ran in an image you can run yourself. Its log names the image in its *Initialize containers* step
(`docker pull ghcr.io/szaghi/fortran-toolchains:...`); the [tags page](/reference/tags) gives the current one for each
toolchain id.

## Reproduce a job in its image

Run the failed command in the same image, on a scratch copy of the project at the failing commit:

```bash
git clone --quiet https://github.com/<owner>/<project> /tmp/repro && git -C /tmp/repro checkout <sha>
docker run --rm -it -v /tmp/repro:/src:ro "$image" bash
# inside the container:
cp -r /src /w && cd /w
fobis fetch                                   # when the project has dependencies
bash scripts/ci/matrix.sh                     # or the job's command
```

Use a copy, never your working tree: the container runs as root, and a build in a mounted tree leaves root-owned files
in it. The image's environment is the job's: the same compilers, `PATH`, `HDF5_ROOT` and contract variables, nothing
installed by the job itself. A job with `apt-packages` installed them first: `apt-get update && apt-get install -y ...`
inside the container does the same.

For a toolchain without an image (`macos-gnu`, `windows-gnu`), the setup actions' scripts tell what was installed:
[Setups](/reference/setups).

## Run a reusable workflow with act

[act](https://github.com/nektos/act) runs GitHub workflows locally in docker, reusable ones included (act 0.2.40 or
newer). Run it on a throwaway repository holding your tree, its `origin` set to the GitHub repository (act takes
`github.repository` from it), the Linux jobs only:

```bash
act push -W .github/workflows/ci.yml -j matrix -P ubuntu-24.04=catthehacker/ubuntu:act-24.04
```

act's limits matter here:

- a checkout with any `ref:` fetches from GitHub instead of using your tree;
- its artifact server rejects `upload-artifact` v7, so jobs that pass artifacts (test's `coverage-docs`) run their
  uploads only on GitHub;
- it does not check the permissions a called workflow requests against the caller's grant: a missing grant fails on
  GitHub only;
- it caches a remote reusable workflow per tag and does not refetch a moved one: after a release of this repository,
  delete `~/.cache/act/szaghi-fortran-toolchains@v1`.

The tutorial ends here. The [cookbook](/cookbook/) answers the next questions, a recipe each.
