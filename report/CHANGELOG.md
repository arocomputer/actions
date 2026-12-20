# Changelog

What changed in `report`, for someone using it. Its releases are tagged
`report/vX.Y.Z`; the [README](../README.md#versions) says what each kind of
number means.

## v1.3.0

A workflow that merges into the default branch itself, as a docs sync does, now closes its issue when it passes. Before, its passing run was always behind the branch it had just moved, so it was ignored and the issue stayed open.

A failed release under a folder (`ts/v1.2.0`) now gets an issue too, one per folder, so one client's good release doesn't close another's failed one.

## v1.2.0

- An issue names the jobs and steps that failed, with links to their logs, and the commit. Its title is `NAME is failing on main`.
- When the workflow passes again, a comment links the run that fixed it before the issue closes.

## v1.1.0

- A failed release gets an issue, `Release vX.Y.Z failed`, which stays open until
  a release succeeds. Add `release` to the `workflows:` list to turn it on.
- Runs started by another workflow count too, so a failed tagging step opens an
  issue as any other failure on the default branch does.

## v1.0.0

The first release of `report` on its own tag. It works exactly as in
`v1.1.1`, the last release shared by every action; that release's
[changelog](https://github.com/arocomputer/actions/blob/v1.1.1/CHANGELOG.md)
has the history before this.
