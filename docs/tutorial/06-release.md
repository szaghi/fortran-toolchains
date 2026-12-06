# 6. Release and install

A release is a pushed tag. A third workflow makes the GitHub release, then installs it on a fresh runner as a user
would:

<<< @/tutorial/workflows/release.yml{yaml}

## The release

[`release`](/reference/workflows/release) builds the tarball `<name>-<tag>.tar.gz`: every non-hidden top-level entry of
the project, without `.git` and the build products. It publishes the release with the tag's section of `CHANGELOG.md` as
its notes, and the one-line installer `scripts/install.sh` as an asset.

The notes are the changelog's section of the tag, as git-cliff writes it:

<<< @/../tests/fixture/CHANGELOG.md{markdown}

<<< @/tutorial/outputs/notes.txt{console}

`/repo` is a clone of this repository: the script is its `scripts/release-notes.py`, which `release` runs from its own
checkout.

`dry-run: true` builds the tarball and the notes and uploads them as an artifact instead of publishing: Selftest
releases the fixture's v1.2.3 so on every run.

## Bundled dependencies

A project with a fobos `[dependencies]` section gets its dependencies fetched by FoBiS and bundled in the tarball
(`bundle-dependencies`, on by default), so a CMake or make build of the release needs neither FoBiS nor a network. The
second fixture, `tests/fixture-deps`, uses PENF:

<<< @/../tests/fixture-deps/fobos{ini}

Its tarball holds `src/third_party/PENF`, and its `CMakeLists.txt` builds PENF from there.

## The install

The release is public once the release job ends. [`install`](/reference/workflows/install) then installs it on a fresh
Ubuntu runner (the `linux-bare` toolchain: GCC at the pin, built by this repository, and no image), through the
release's own installer, once with each build system the tarball carries: make, CMake, FoBiS, fpm. A failure there flags
a broken release; it cannot block it, the release already exists.

It is a second job of the release workflow because a release published with the workflow's `GITHUB_TOKEN` starts no
other workflow.

Next: [when CI fails](./07-failures).
