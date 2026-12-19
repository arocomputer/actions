# Changelog

What changed in `triage`, for someone using it. Its releases are tagged
`triage/vX.Y.Z`; the [README](../README.md#versions) says what each kind of
number means.

## v1.2.0

- `rules` in `labels.json` changes or turns off what triage adds on its own: `ci`, `documentation`, `breaking` and `needs info`.
- `fields` names the issue form's area and platform questions, when they aren't called Area and Platform.
- An area's or platform's own `"label"` is used, matching `labels` v1.2.0.
- A `config` input says where the label file is, as `labels` has.

## v1.1.0

An area named with a prefix of its own, such as `go: protocols`, is added as
that label instead of `area: go: protocols`, matching `labels` v1.1.0.

## v1.0.0

The first release of `triage` on its own tag. It works exactly as in
`v1.1.1`, the last release shared by every action; that release's
[changelog](https://github.com/arocomputer/actions/blob/v1.1.1/CHANGELOG.md)
has the history before this.
