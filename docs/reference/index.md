# Reference

What the toolchains are made of and how they behave, each fact in one place.

| Page | What it holds |
|---|---|
| [Images](/reference/images) | the flavours, each vendor's compiler, MPI and base, the tools, the environment an image sets, sizes, the build-time checks |
| [Toolchain ids and versioning](/reference/toolchains) | the ids the workflows take and how they resolve; the `v1` tag; `toolchains-ref` |
| [The environment contract](/reference/contract) | the variables and commands every toolchain exports |
| [Setups](/reference/setups) | macOS, Windows and a fresh Linux runner, where containers cannot run |
| [Reusable workflows](/reference/workflows) | what each workflow does, a project's CI, permissions |
| [Versions](/reference/versions) | the version rule, CI-only pins, the pin checks, what is newer upstream |
| [Scripts](/reference/scripts) | `build.sh`, `plan.sh`, `release.sh`, the checks, the script tests |

Generated at every build from the files they describe, so they cannot drift:

- [Image tags and toolchain ids](/reference/tags): every image Build publishes, and what each toolchain id runs in;
- [Pins](/reference/pins): `versions.env`, the version of every component, with the reason for each;
- the reusable workflows, one page each, with their inputs and outputs: [`test`](/reference/workflows/test),
  [`matrix`](/reference/workflows/matrix), [`generated`](/reference/workflows/generated), [`fpm`](/reference/workflows/fpm),
  [`docs`](/reference/workflows/docs), [`release`](/reference/workflows/release), [`install`](/reference/workflows/install);
- the setup actions: [`setup-macos`](/reference/actions/setup-macos), [`setup-windows`](/reference/actions/setup-windows),
  [`setup-linux-bare`](/reference/actions/setup-linux-bare).
