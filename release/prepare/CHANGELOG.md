# Changelog

What changed in `release/prepare`, for someone using it. Its releases are tagged
`release/prepare/vX.Y.Z`; the [README](../../README.md#versions) says what each kind of
number means.

## v1.3.1

In a changelog several clients share, a release goes below every client's Unreleased section, above the releases before it. It used to go right under its own client's Unreleased, which split the Unreleased sections and left the releases out of order.

## v1.3.0

A version under a folder releases one client of several. `tag: go/v1.2.0` moves the notes under `## go/Unreleased` to `## go/v1.2.0 · DATE`, opens the pull request from `release/go/v1.2.0` and leaves every other section alone. A changelog with no `## go/Unreleased` section uses `## Unreleased`, as before.

## v1.2.0

Releases come from the repository's default branch, whatever its name, instead of always `main`.

## v1.1.0

The pull request shows the release's notes, and running it again refreshes them. It says what to do instead of how tagging works, and promises a comment with the approval link: add [`release/status`](../README.md) to post it.

## v1.0.0

The first release: `release/prepare` opens the pull request that releases a version, with its changelog section and, for a package, its version set. Merging it is the release.
