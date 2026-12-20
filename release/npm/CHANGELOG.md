# Changelog

What changed in `release/npm`, for someone using it. Its releases are tagged
`release/npm/vX.Y.Z`; the [README](../../README.md#versions) says what each kind of
number means.

## v1.1.1

Waits up to five minutes for npm to serve a version it has accepted, instead of 75 seconds. A release could fail after publishing, while npm was still processing the package.

## v1.1.0

A release tag may sit under folders, such as `ts/v1.2.0`. The tarball must hold the version after them, `1.2.0`.

## v1.0.0

The first release: `release/npm` publishes a release's package tarball to npm by trusted publishing, with no npm token, and is safe to rerun.
