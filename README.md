# Aro's actions

The GitHub Actions every Aro repository shares: the checks, labels, failure
reports and release steps that work the same everywhere. Each action does one
job and leaves the rest to the repository. A release shares how it's checked,
noted, published and put in Homebrew, while each repository keeps its own
build, formula and tests.

These are for Aro's repositories. Fischer's personal projects use their own
copy, [fschrhunt/actions](https://github.com/fschrhunt/actions).

## Which ones a repository needs

| Every repository | When |
| --- | --- |
| [`lint`](#lint) and [`secrets`](#secrets) in `guard.yml` | Always. Their checks, **Lint workflows** and **Scan for secrets**, are required on `main` by the org's Guard ruleset. |
| [`updates`](#updates) in `updates.yml` | Always, so Dependabot's pull requests say what they update. |
| [`labels`](#labels) and [`triage`](#triage), with `.github/labels.json` | Always: one label set, applied as issues and pull requests arrive. |
| [`report`](#report) in `report.yml` | When a workflow runs on `main` (CI, deploys, syncs) and its failures should open an issue. |

| Some repositories | When |
| --- | --- |
| [`docs`](#docs) | The product's docs and changelog appear on aro.computer. |
| [`release/check`, `notes`, `publish`](#release) | The repository publishes GitHub releases from `vX.Y.Z` tags. |
| [`release/formula`](#release) | Its releases install with Homebrew from [arocomputer/homebrew-tap](https://github.com/arocomputer/homebrew-tap). |

[arocomputer/ask](https://github.com/arocomputer/ask/tree/main/.github/workflows)
uses all of them, so its workflows are the reference to copy from. Agents
setting up or changing a repository should read [AGENTS.md](AGENTS.md) first.

## Using one

Pin every action to a full commit, with the branch in a comment:

```yaml
- uses: arocomputer/actions/lint@<40-character commit> # main
```

`gh api repos/arocomputer/actions/commits/main -q .sha` prints the commit to pin.
Dependabot's `github-actions` updates keep pins current, so a change here
reaches every repository within a week. Every action is tested in this
repository's CI, which also checks itself with `lint` and `secrets`.

| Action | What it does |
| --- | --- |
| [`updates`](#updates) | Describes Dependabot pull requests by what they update |
| [`lint`](#lint) | Checks workflows with actionlint, ShellCheck and zizmor, at pinned versions |
| [`secrets`](#secrets) | Scans full git history for secrets with Gitleaks |
| [`report`](#report) | Keeps one issue open per workflow failing on the default branch |
| [`labels`](#labels) | Keeps every repository's labels in one shared, colored set |
| [`triage`](#triage) | Labels pull requests and issues by area, platform and kind |
| [`docs`](#docs) | Asks aro.computer to publish a product's docs and changelog |
| [`release/check`](#release) | Checks a release tag before anything is built |
| [`release/notes`](#release) | Writes a release's notes from its changelog section |
| [`release/publish`](#release) | Publishes the GitHub release |
| [`release/formula`](#release) | Puts the release's Homebrew formula in a tap |

## `updates`

Gives each Dependabot pull request a title and description that say what it
updates. Instead of "Bump the "dependencies" group with 1 update across multiple
ecosystems" and a page about Dependabot itself, a pull request reads:

> **chore(deps): update marked, @types/node and prettier**
>
> Minor and patch releases only.
>
> | Package | Version | Type | Used by | |
> | --- | --- | --- | --- | --- |
> | [marked](https://github.com/markedjs/marked) | 18.0.11 → 18.4.1 | Minor | Runtime | [Changes](https://github.com/markedjs/marked/compare/v18.0.11...v18.4.1) |
> | [prettier](https://github.com/prettier/prettier) | 3.9.10 → 3.10.3 | Minor | Development | [Changes](https://github.com/prettier/prettier/compare/3.9.10...3.10.3) |

- The title names the packages and keeps the repository's own prefix, such as
  `build(deps)`. The squash commit takes it, so history reads the same way.
- **Used by** comes from the default branch: `Runtime` and `Development` from
  every `package.json`, `go.mod` and `Cargo.toml`, `CI` for actions its
  workflows use, and `Indirect` for anything else.
- A major update is named in the first line, with a prompt to read its release
  notes. Each package's release notes stay, folded under its name.
- A description it already wrote is left alone, and so is one Dependabot is
  rebasing. When Dependabot rewrites its description, it's described again.

Add `.github/workflows/updates.yml` to a repository:

```yaml
name: Describe updates

on:
  pull_request_target: # zizmor: ignore[dangerous-triggers] -- only trusted default-branch code and API metadata
    types: [opened, reopened, edited, synchronize]

permissions: {}

jobs:
  describe:
    name: Describe the update
    if: >-
      github.event.pull_request.user.login == 'dependabot[bot]' &&
      github.event.pull_request.head.repo.full_name == github.repository
    runs-on: ubuntu-latest
    timeout-minutes: 5
    permissions:
      contents: read
      pull-requests: write
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          ref: ${{ github.sha }}
          persist-credentials: false
      - uses: arocomputer/actions/updates@<commit> # main
        with:
          token: ${{ github.token }}
```

It checks out the default branch (`github.sha` is the base for
`pull_request_target`) to read the manifests, and never checks out or runs the
pull request. The job's token can only read contents and edit pull requests, and
its edits start no workflows, so its own rewrite doesn't run it again.

## `lint`

Runs actionlint (with ShellCheck on every `run:` script) and zizmor over
`.github/workflows`, both downloaded at pinned versions and checked against
pinned checksums, on a Linux x64 runner.

```yaml
- uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
  with:
    persist-credentials: false
- uses: arocomputer/actions/lint@<commit> # main
  with:
    shellcheck: "true"      # false to skip ShellCheck
    min-severity: medium    # the lowest zizmor finding that fails
    ignore: ""              # actionlint messages to ignore, one regex per line
```

## `secrets`

Scans every commit with Gitleaks' built-in rules. The repository can't switch
detection off: a `.gitleaksignore` fails the scan and inline allow comments are
ignored. A finding that isn't a secret, such as a public key or a test fixture,
is accepted by listing its fingerprint (`commit:file:rule:line`, from the
failing scan's report) in a file named by `allow`, one per line, with `#`
comments. Each entry accepts that one finding, so a new secret still fails.
Check out with `fetch-depth: 0`.

```yaml
- uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
  with:
    fetch-depth: 0
    persist-credentials: false
- uses: arocomputer/actions/secrets@<commit> # main
  with:
    allow: .github/secrets.allow   # optional
```

## `report`

Keeps one issue open per watched workflow that's failing on the default branch,
updates it on repeat failures and closes it when the workflow passes. Pull
request runs, forks, cancellations and superseded runs change nothing. It reads
run metadata only.

```yaml
on:
  workflow_run: # zizmor: ignore[dangerous-triggers] -- only trusted default-branch code and API metadata
    workflows: [CI, Release]
    types: [completed]
permissions: {}
jobs:
  report:
    runs-on: ubuntu-latest
    permissions:
      actions: read
      issues: write
    steps:
      - uses: arocomputer/actions/report@<commit> # main
        with:
          token: ${{ github.token }}
```

## `docs`

Sends aro.computer a `docs` dispatch, so its Sync docs workflow publishes the
product's guides and changelog within minutes. Use thearobot's `BOT_TOKEN`, from
the `Automations` environment.

```yaml
on:
  push:
    branches: [main]
    paths: ["docs/**", CHANGELOG.md]
jobs:
  publish:
    runs-on: ubuntu-latest
    environment: Automations
    steps:
      - uses: arocomputer/actions/docs@<commit> # main
        with:
          token: ${{ secrets.BOT_TOKEN }}
```

## `release`

Four actions for the parts every release shares. The repository keeps what's
its own: how it tags, builds and tests, and how its formula installs.

- **`release/check`** checks a tag before anything is built: `vX.Y.Z` (or
  `vX.Y.Z-suffix` for a pre-release), a nonempty `## vX.Y.Z` changelog section,
  CI passed on main, and where the tag sits. `mode: on-main` is for a tag on
  main; `mode: release-commit` is for a tag on one commit on top of main that
  only adds its notes to the changelog. Check out with `fetch-depth: 0`.
- **`release/notes`** writes the tag's changelog section to a file. Anything
  after the tag in the heading, such as a date, is ignored.
- **`release/publish`** creates the GitHub release with the files and notes; a
  tag with a suffix becomes a pre-release.
- **`release/formula`** commits a formula the repository generated to
  `Formula/NAME.rb` in a tap, only while the tag is the latest stable release.
  Run it in a concurrency group.

```yaml
check:
  steps:
    - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
      with:
        fetch-depth: 0
        persist-credentials: false
    - uses: arocomputer/actions/release/check@<commit> # main
      with:
        tag: ${{ github.ref_name }}
        mode: release-commit
        token: ${{ github.token }}
release:
  needs: check
  permissions:
    contents: write
  steps:
    # ...the repository's own build, writing dist/...
    - id: notes
      uses: arocomputer/actions/release/notes@<commit> # main
      with:
        tag: ${{ github.ref_name }}
    - uses: arocomputer/actions/release/publish@<commit> # main
      with:
        tag: ${{ github.ref_name }}
        files: |
          dist/*.tar.gz
          dist/checksums.txt
        notes: ${{ steps.notes.outputs.file }}
        token: ${{ github.token }}
formula:
  needs: release
  concurrency:
    group: homebrew-formula
  steps:
    - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
      with:
        persist-credentials: false
    - run: .github/release/formula.sh "$TAG" > tool.rb   # the repository's own formula
    - uses: arocomputer/actions/release/formula@<commit> # main
      with:
        tag: ${{ github.ref_name }}
        formula: tool.rb
        tap: arocomputer/homebrew-tap
        name: tool
        token: ${{ secrets.BOT_TOKEN }}
```

## `labels`

Keeps a repository's labels in line with one shared set, colored by family from
Aro's palette, so the color says what kind of label it is before you read it:

| Family | Color | Labels |
| --- | --- | --- |
| Broken | orange `f74d10` | `bug` |
| New | blue `0239d2` | `enhancement` |
| Docs | cream `f3ead6` | `documentation` |
| Risk | salmon `e88873` | `security`, `breaking` |
| Waiting on someone | yellow `faae11` | `status: needs info`, `status: blocked` |
| Go | lime `dce64b` | `status: ready`, `good first issue`, `help wanted` |
| Upkeep | bubble `e9e9eb` | `dependencies`, `ci` |
| Where | paper `f1f0ed` | `area: NAME`, the repository's own |
| Platform | rule `a8a7a2` | `platform: NAME`, the repository's own |

The set lives in [labels/set.json](labels/set.json). A repository adds its own
areas, platforms and path rules in `.github/labels.json`:

```json
{
  "areas": {
    "tui": {"description": "The terminal interface", "paths": ["internal/tui/**"]},
    "git": {"description": "Reading diffs and history", "paths": ["internal/git/**"]}
  },
  "platforms": ["macOS", "Linux"],
  "paths": {"security": ["internal/auth/**"]}
}
```

Each run creates what's missing and fixes colors and descriptions. It renames
old names in place, so issues keep them (`github_actions` becomes `ci`,
`area:x` becomes `area: x`), and deletes retired ones such as `wontfix` or
Dependabot's language labels, but never a label still on an open issue or pull
request. Labels it doesn't know are left alone.

```yaml
on:
  push:
    branches: [main]
    paths: [.github/labels.json, .github/workflows/labels.yml]
  schedule:
    - cron: "17 6 * * 1" # weekly: retires labels once nothing open uses them
  workflow_dispatch:
jobs:
  sync:
    runs-on: ubuntu-latest
    permissions:
      issues: write
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          persist-credentials: false
      - uses: arocomputer/actions/labels@<commit> # main
        with:
          token: ${{ github.token }}
```

## `triage`

Labels as things arrive, from `.github/labels.json` on the default branch:

- A pull request gets `area: NAME` for each area whose paths it changes, a label
  from `paths` for each that matches, `ci` for workflow and Dependabot changes,
  `documentation` when it only changes docs, and `breaking` for a conventional
  title with `!` (`feat!: ...`). Dependabot's own pull requests are skipped; its
  config labels them.
- An issue gets the areas and platform its form's **Area** and **Platform**
  dropdowns name. Give the dropdowns exactly those labels and the area names as
  options.
- When an issue's author replies, `status: needs info` comes off.

It only adds labels, and never removes one a person added. It reads files and
config through the API and never checks out the pull request, so it's safe on
`pull_request_target`.

```yaml
on:
  pull_request_target: # zizmor: ignore[dangerous-triggers] -- reads metadata through the API, never runs the pull request
    types: [opened, reopened, synchronize, edited]
  issues:
    types: [opened, edited]
  issue_comment:
    types: [created]
jobs:
  triage:
    runs-on: ubuntu-latest
    permissions:
      contents: read
      issues: write
      pull-requests: write
    steps:
      - uses: arocomputer/actions/triage@<commit> # main
        with:
          token: ${{ github.token }}
```

