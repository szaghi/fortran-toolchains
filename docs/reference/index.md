# Reference

The facts that live in the repository's files are rendered from them at every build, so they cannot drift:

- [Image tags and toolchain ids](/reference/tags): every image Build publishes, and what each toolchain id runs in;
- [Pins](/reference/pins): `versions.env`, the version of every component, with the reason for each;
- the reusable workflows, one page each, with their inputs and outputs: [`test`](/reference/workflows/test),
  [`matrix`](/reference/workflows/matrix), [`generated`](/reference/workflows/generated), [`fpm`](/reference/workflows/fpm),
  [`docs`](/reference/workflows/docs), [`release`](/reference/workflows/release), [`install`](/reference/workflows/install);
- the setup actions for runners without containers: [`setup-macos`](/reference/actions/setup-macos),
  [`setup-windows`](/reference/actions/setup-windows), [`setup-linux-bare`](/reference/actions/setup-linux-bare).

The rest of the reference (the images' contents, the environment contract, the setups, the version rule, the scripts)
is being moved here from the [README](https://github.com/szaghi/fortran-toolchains#readme)
([#7](https://github.com/szaghi/fortran-toolchains/issues/7)).
