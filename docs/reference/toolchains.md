<script setup>
import { data as v } from './versions.data.mts'
</script>

# Toolchain ids and versioning

## Ids carry no version

The reusable workflows take toolchain ids: `linux-gnu`, `linux-nvhpc`, `linux-nvhpc-ng`, `linux-oneapi`, `linux-amd`, `linux-lfortran`,
`macos-gnu`, `windows-gnu`. An id names a vendor and a platform, never a version. `scripts/plan.sh` resolves each id
when the workflow runs:

- `linux-<vendor>`: the vendor's current image, tagged by `scripts/build.sh` from `versions.env`. The `full` flavour, or
  `lite` for a vendor without `full` (`linux-lfortran`: no MPI, no HDF5);
- with `display: true` (the [`matrix`](/reference/workflows/matrix) input): the `-gui` image. A vendor without `gui`
  fails the plan (`linux-lfortran`, exit 2);
- `macos-gnu`, `windows-gnu`: a runner of that platform and its [setup action](/reference/setups).

So a version bump in this repository reaches every project at its next run, with no edit of its workflows. A vendor
that gains a `full` flavour moves its callers to it the same way. What each id resolves to today:
[Image tags and toolchain ids](/reference/tags).

```bash
scripts/plan.sh linux-gnu linux-lfortran macos-gnu      # the matrices the matrix workflow runs
scripts/plan.sh --display linux-gnu                     # the -gui image
```

The variable `TOOLCHAIN` inside a job carries the version (<code>linux-gnu-{{ v.mm.GCC }}</code>): see the
[environment contract](/reference/contract).

## The workflows are versioned by a major tag

The callers pin the workflows to `v1`, a moving major tag:

```yaml
uses: szaghi/fortran-toolchains/.github/workflows/matrix.yml@v1
```

A workflow uses this repository's scripts and actions from a checkout at its input `toolchains-ref` (default `v1`, the
same tag), into `.fortran-toolchains/`, by local path: `uses:` takes no expressions, and pinning `@v1` inside a
workflow would test the released actions instead of the commit. `toolchains-ref: ''` means the caller's own checkout,
which only this repository's Selftest and Site use.

`scripts/release.sh X.Y.Z` tags a release and moves `v1` to it, once *Build*, *Contract*, *Selftest* and *Site* are
green for that commit. A breaking change of a workflow's inputs is a new major (`v2`) and a new default
`toolchains-ref`. Images are versioned by their own tags, resolved at run time.
