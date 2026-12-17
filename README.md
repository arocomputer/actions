# Aro's actions

The GitHub Actions every Aro repository shares: the checks, labels, failure
reports and release steps that work the same everywhere. Each action does one
job and leaves the rest to the repository. A release shares how it's checked,
noted, published and put in Homebrew, while each repository keeps its own
build, formula and tests.

They're built for Aro's repositories, and all but `docs` work in any
repository. Fischer's personal projects use their own copy,
[fschrhunt/actions](https://github.com/fschrhunt/actions).

| Action                        | What it does                                                     |
| ----------------------------- | ---------------------------------------------------------------- |
| [`lint`](lint/)               | Checks workflows with actionlint, ShellCheck and zizmor          |
| [`secrets`](secrets/)         | Scans every commit for secrets with Gitleaks                     |
| [`updates`](updates/)         | Describes Dependabot pull requests by what they update           |
| [`report`](report/)           | Keeps one issue open per workflow failing on the default branch  |
| [`labels`](labels/)           | Keeps a repository's labels in one shared, colored set           |
| [`triage`](triage/)           | Labels pull requests and issues by area, platform and kind       |
| [`release/check`](release/)   | Checks a release tag before anything is built                    |
| [`release/notes`](release/)   | Writes a release's notes from its changelog section              |
| [`release/publish`](release/) | Publishes the GitHub release                                     |
| [`release/formula`](release/) | Puts the release's Homebrew formula in a tap                     |
| [`docs`](docs/)               | Asks aro.computer to publish an Aro product's docs and changelog |

Each folder's README says what its action does, its inputs, and the workflow to
copy.

## Using them

Pin each action to the commit of a release, with the version in a comment:

```yaml
- uses: arocomputer/actions/lint@<commit> # v1.1.0
```

`gh api repos/arocomputer/actions/releases/latest -q .tag_name` names the latest
release and `gh api repos/arocomputer/actions/commits/<tag> -q .sha` its commit.
Then let Dependabot move them: with every update in one group, each week brings
one pull request for everything, these actions included, and `updates` titles
it by what it updates. For a repository with more than one ecosystem, join them
in one multi-ecosystem group:

```yaml
# .github/dependabot.yml
version: 2
multi-ecosystem-groups:
  dependencies:
    open-pull-requests-limit: 1
    schedule:
      interval: weekly
updates:
  - package-ecosystem: github-actions
    directory: /
    labels: [dependencies]
    patterns: ["*"]
    multi-ecosystem-group: dependencies
  - package-ecosystem: npm
    directory: /
    labels: [dependencies]
    patterns: ["*"]
    multi-ecosystem-group: dependencies
```

The actions run on Linux x64 runners. `lint` and `secrets` need nothing else;
the Python actions use the runner's own Python 3 and `gh`.

## Which ones an Aro repository needs

| Every repository                                                        | When                                                                                                                  |
| ----------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------- |
| [`lint`](lint/) and [`secrets`](secrets/) in `guard.yml`                | Always. Their checks, **Lint workflows** and **Scan for secrets**, are required on `main` by the org's Guard ruleset. |
| [`updates`](updates/) in `updates.yml`                                  | Always, so Dependabot's pull requests say what they update.                                                           |
| [`labels`](labels/) and [`triage`](triage/), with `.github/labels.json` | Always: one label set, applied as issues and pull requests arrive.                                                    |
| [`report`](report/) in `report.yml`                                     | When a workflow runs on `main` (CI, deploys, syncs) and its failures should open an issue.                            |

| Some repositories                               | When                                                                                                             |
| ----------------------------------------------- | ---------------------------------------------------------------------------------------------------------------- |
| [`docs`](docs/)                                 | The product's docs and changelog appear on aro.computer.                                                         |
| [`release/check`, `notes`, `publish`](release/) | The repository publishes GitHub releases from `vX.Y.Z` tags.                                                     |
| [`release/formula`](release/)                   | Its releases install with Homebrew from [arocomputer/homebrew-tap](https://github.com/arocomputer/homebrew-tap). |

[arocomputer/ask](https://github.com/arocomputer/ask/tree/main/.github/workflows)
uses all of them, so its workflows are the reference to copy from. Agents
setting up or changing a repository should read [AGENTS.md](AGENTS.md) first.

## Versions

Every action shares one version, released together; [CHANGELOG.md](CHANGELOG.md)
says what each release changed.

- **Major** (v2.0.0): an input, output or behavior a workflow relies on changes
  or goes away. The changelog says how to move.
- **Minor** (v1.1.0): a new action, input or behavior that changes nothing
  existing.
- **Patch** (v1.0.1): a fix, or a tool moved to a newer release.

Releases are immutable: once published, a version's tag and notes never change.
There is no moving `v1` tag; pin a commit and let Dependabot move it.

## Working on them

```sh
./x test      # every action's tests
./x lint      # actionlint and zizmor, as lint runs them
./x secrets   # Gitleaks over the whole history
./x check     # all three; CI runs the same
```

The tools `lint` and `secrets` download are pinned, with checksums, in
[tools.json](tools.json). The weekly Tools workflow moves them to releases at
least a week old and opens a pull request. Shared Python lives in [lib/](lib/).

To release, rename `## Unreleased` in CHANGELOG.md to the new version in a pull
request. When it merges and CI passes on main, the Release workflow tags that
commit and publishes the release, using this repository's own `release` actions.
