# Changelog

What changed in `release/check`, for someone using it. Its releases are tagged
`release/check/vX.Y.Z`; the [README](../../README.md#versions) says what each kind of
number means.

## v1.3.0

A tag under a folder is checked against the section headed by the whole tag (`## go/v1.2.0`) when the changelog has one, and by its version (`## v1.2.0`) otherwise, as before.

## v1.2.0

A release tag may sit under folders, such as `ts/v1.2.0`. Its changelog section is the version's, `## v1.2.0`.

## v1.1.0

Releases come from the repository's default branch, whatever its name, instead of always `main`.

## v1.0.0

The first release of `release/check` on its own tag. It works exactly as in
`v1.1.1`, the last release shared by every action; that release's
[changelog](https://github.com/arocomputer/actions/blob/v1.1.1/CHANGELOG.md)
has the history before this.
