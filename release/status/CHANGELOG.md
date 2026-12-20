# Changelog

What changed in `release/status`, for someone using it. Its releases are tagged
`release/status/vX.Y.Z`; the [README](../../README.md#versions) says what each kind of
number means.

## v1.2.0

Finds the pull request `release/prepare` opens for a version under a folder, from the branch `release/go/v1.2.0`. Branches named by the version alone are still found.

## v1.1.0

A release tag may sit under folders, such as `ts/v1.2.0`. The comment speaks of the version, `v1.2.0`, and links the tag's release.

## v1.0.0

The first release: `release/status` keeps one comment on a release's pull request, with the link to approve it once it's built, then where to get it or what failed.
