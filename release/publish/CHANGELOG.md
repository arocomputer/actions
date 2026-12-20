# Changelog

What changed in `release/publish`, for someone using it. Its releases are tagged
`release/publish/vX.Y.Z`; the [README](../../README.md#versions) says what each kind of
number means.

## v1.2.1

Rerunning a release no longer uploads files that are already there unchanged. Replacing one took it offline for a moment, so a download could fail while a rerun ran.

## v1.2.0

The new `latest` input says whether GitHub marks the release "Latest". A repository that releases several clients can keep the mark on one of them. Left out, GitHub decides, as before.

## v1.1.0

The new `title` input gives the release a title other than its tag, such as `v1.2.0` for the tag `ts/v1.2.0`. A tag under a folder is a pre-release by its version's suffix.

## v1.0.1

- Rerunning a release whose later steps failed works: the existing release gets
  its files and notes again, instead of stopping at "release already exists".

## v1.0.0

The first release of `release/publish` on its own tag. It works exactly as in
`v1.1.1`, the last release shared by every action; that release's
[changelog](https://github.com/arocomputer/actions/blob/v1.1.1/CHANGELOG.md)
has the history before this.
