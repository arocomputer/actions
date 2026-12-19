# Changelog

What changed in `labels`, for someone using it. Its releases are tagged
`labels/vX.Y.Z`; the [README](../README.md#versions) says what each kind of
number means.

## v1.2.0

- An area or platform can give its exact label with `"label"`, such as `fixtures` instead of `area: fixtures`. The old label is renamed, so issues keep it.
- `labels.json` can hold `rules` and `fields` for [`triage`](../triage/), and a rule naming a label the repository lacks fails.

## v1.1.0

An area named with a prefix of its own, such as `go: protocols`, becomes that
label as written instead of `area: go: protocols`, so a repository can label by
client or product. Names without a prefix still become `area: NAME`.

## v1.0.0

The first release of `labels` on its own tag. It works exactly as in
`v1.1.1`, the last release shared by every action; that release's
[changelog](https://github.com/arocomputer/actions/blob/v1.1.1/CHANGELOG.md)
has the history before this.
