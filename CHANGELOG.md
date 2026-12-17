# Changelog

Every action in this repository shares one version. What changed, for someone
using them; the README's "Versions" section says what each kind of number means.

## v1.1.1

- When a GitHub API call fails, the Python actions (`labels`, `report`, `triage`,
  `updates`) now print GitHub's own error, and a server error (5xx), which passes
  on its own, is tried once more before the job fails.
- `triage` treats only a missing `.github/labels.json` as "no areas"; any other
  error reading it fails the job instead of quietly labeling without areas.

## v1.1.0

Labels in color: every label in the shared set now has its own saturated color,
so labels tell apart at a glance, in light and dark, instead of most of them
reading as grey.

- `labels`: `documentation`, `breaking`, `status: blocked`, `status: ready`,
  `help wanted`, `dependencies` and `ci` each have their own color; `bug`,
  `enhancement`, `security`, `status: needs info` and `good first issue` keep
  theirs. The next sync recolors existing labels in place.
- `labels`: each area takes its own color from a palette of eight, in the order
  `labels.json` lists them, and an area can name its own `color`. Each platform
  has one color everywhere. A custom `set` names `areas` (a list of colors) and
  `platforms` (colors by name) instead of `area` and `platform`.
- The `triage` and `updates` READMEs say how to allow `pull_request_target`,
  which GitHub now blocks in public repositories by default.

## v1.0.0

The first release: the actions Aro's repositories already use, now versioned.

- `lint` checks workflows with actionlint, ShellCheck and zizmor.
- `secrets` scans every commit with Gitleaks, accepting only listed findings.
- `updates` describes Dependabot pull requests by what they update.
- `report` keeps one issue open per workflow failing on the default branch.
- `labels` keeps a repository's labels in one shared, colored set. New: `set`
  brings a label set of your own, and `dry-run` shows what would change.
- `triage` labels pull requests and issues by area, platform and kind.
- `release/check`, `notes`, `publish` and `formula` check, describe and publish
  a release and put it in a Homebrew tap. `publish` no longer needs files to
  attach.
- `docs` asks aro.computer to publish an Aro product's docs and changelog.
- The tools `lint` and `secrets` run are pinned in `tools.json`: actionlint
  1.7.12, zizmor 1.30.1 and Gitleaks 8.30.1.
