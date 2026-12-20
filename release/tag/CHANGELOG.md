# Changelog

What changed in `release/tag`, for someone using it. Its releases are tagged
`release/tag/vX.Y.Z`; the [README](../../README.md#versions) says what each kind of
number means.

## v2.3.0

With `name: go/{tag}`, a changelog that heads sections by their whole tag (`## go/v1.2.0`) releases only the sections under that folder, so two clients can share one changelog and release on their own. A changelog with no heading under a folder is read by its bare versions, as before.

## v2.2.1

A version already released under its bare tag is no longer tagged again when `name` is first set. v2.2.0 tagged the changelog's newest version a second time, as `ts/v1.2.0`, on whatever commit main was at.

## v2.2.0

The new `name` input names the release's own tag, with `{tag}` for the version: `ts/{tag}` tags `ts/v1.2.0` and no bare `v1.2.0`. Left out, the tag is the bare version, as before.

## v2.1.0

Releases come from the repository's default branch, whatever its name, instead of always `main`.

## v2.0.0

Merging the release pull request is now the release. `release/tag` finds the version itself, as the changelog's newest one without a tag, and does nothing when there isn't one.

To move from v1: open the release pull request with `release/prepare`, and run `release/tag` when CI finishes on main instead of from a `workflow_dispatch`, as the [README](../README.md) shows. Check out that run's commit with `fetch-depth: 0`. The inputs `tag`, `commit` and `dry-run` are gone, and `also` takes `go/{tag}`.

## v1.0.0

The first release: `release/tag` tags the main commit a release was requested for, with any extra tags such as `go/vX.Y.Z`, after checking main, CI, the changelog and that the tags are new.
