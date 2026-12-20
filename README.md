# Aro's actions

The GitHub Actions every Aro repository shares: the checks, labels, failure
reports and release steps that work the same everywhere. Each action does one
job and leaves the rest to the repository. A release shares how it's checked,
noted, published and put in Homebrew, while each repository keeps its own
build, formula and tests.

They're built for Aro's repositories, and all but `docs` work in any
repository.

| Action                        | What it does                                                     |
| ----------------------------- | ---------------------------------------------------------------- |
| [`lint`](lint/)               | Checks workflows with actionlint, ShellCheck and zizmor          |
| [`secrets`](secrets/)         | Scans every commit for secrets with Gitleaks                     |
| [`updates`](updates/)         | Describes Dependabot pull requests by what they update           |
| [`report`](report/)           | Keeps one issue open per workflow failing on main or a release   |
| [`labels`](labels/)           | Keeps a repository's labels in one shared, colored set           |
| [`triage`](triage/)           | Labels pull requests and issues by area, platform and kind       |
| [`release/prepare`](release/) | Opens the pull request that releases a version                   |
| [`release/tag`](release/)     | Tags a release once its pull request merges and CI passes        |
| [`release/check`](release/)   | Checks a release tag before anything is built                    |
| [`release/notes`](release/)   | Writes a release's notes from its changelog section              |
| [`release/publish`](release/) | Publishes the GitHub release                                     |
| [`release/status`](release/)  | Links the approval, then the result, on a release's pull request |
| [`release/npm`](release/)     | Publishes the release's package to npm, with no token            |
| [`release/formula`](release/) | Puts the release's Homebrew formula in a tap                     |
| [`docs`](docs/)               | Asks aro.computer to publish an Aro product's docs and changelog |
| [`skills`](skills/)           | Keeps skills copied into `.agents/skills/` the same as their source |

Each folder's README says what its action does, its inputs, and the workflow to
copy.

## Using them

Each action has its own releases, tagged with its path and version
(`lint/v1.2.0`, `release/notes/v1.0.0`). Pin each one to the commit of its
latest release, with the tag in a comment:

```yaml
- uses: arocomputer/actions/lint@<commit> # lint/v1.2.0
```

This prints an action's latest commit and tag:

```sh
git ls-remote --tags --sort=-v:refname https://github.com/arocomputer/actions 'lint/v*' | head -1
```

Then let Dependabot move them. It only offers a pin tags with the same path,
so `lint/v1.2.0` moves to `lint/v1.3.0` and never to another action's tag. with every update in one group, each week brings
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
  - package-ecosystem: bun # or npm, whichever lockfile the repository keeps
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
| [`lint`](lint/) and [`secrets`](secrets/) in `guard.yml`                | Always. Their checks, `workflows` and `secrets`, are required on `main` by the org's Guard ruleset.                   |
| [`updates`](updates/) in `updates.yml`                                  | Always, so Dependabot's pull requests say what they update.                                                           |
| [`labels`](labels/) and [`triage`](triage/), with `.github/labels.json` | Always: one label set, applied as issues and pull requests arrive.                                                    |
| [`report`](report/) in `report.yml`                                     | When a workflow runs on `main` or a release tag (CI, deploys, releases) and its failures should open an issue.        |

| Some repositories                               | When                                                                                                             |
| ----------------------------------------------- | ---------------------------------------------------------------------------------------------------------------- |
| [`docs`](docs/)                                 | The product's docs and changelog appear on aro.computer.                                                         |
| [`skills`](skills/)                             | It copies shared skills into `.agents/skills/`, pinned in `.agents/skills.json`.                                 |
| [`release/prepare`, `tag`, `check`, `notes`, `publish`, `status`](release/) | The repository publishes GitHub releases from `vX.Y.Z` tags.                                                     |
| [`release/npm`](release/)                       | Its releases publish a package to npm.                                                                           |
| [`release/formula`](release/)                   | Its releases install with Homebrew from [arocomputer/homebrew-tap](https://github.com/arocomputer/homebrew-tap). |

[arocomputer/ask](https://github.com/arocomputer/ask/tree/main/.github/workflows)
uses all of them, so its workflows are the reference to copy from. Agents
setting up or changing a repository should read [AGENTS.md](AGENTS.md) first.

## Versions

Each action has its own version, and a `CHANGELOG.md` in its folder saying
what each release changed. An action releases only when it changes, so a pin
moves only for changes to the action it names.

- **Major** (v2.0.0): an input, output or behavior a workflow relies on changes
  or goes away. The changelog says how to move.
- **Minor** (v1.1.0): a new action, input or behavior that changes nothing
  existing.
- **Patch** (v1.0.1): a fix, or a tool moved to a newer release.

Releases are immutable: once published, a version's tag and notes never change.
There is no moving `lint/v1` tag; pin a commit and let Dependabot move it. The
tags `v1.0.0` to `v1.1.1` are from before each action had its own version, when
one tag covered them all; pins to them still work.

## Working on them

```sh
./x hooks     # once per clone: the pre-commit hook
./x test      # every action's tests
./x lint      # actionlint and zizmor, as lint runs them
./x secrets   # Gitleaks over the whole history
./x versions  # every action changed since its last release has a changelog line
./x check     # all four; CI runs the same
```

The tools `lint` and `secrets` download are pinned, with checksums, in
[tools.json](tools.json). The weekly Tools workflow moves them to releases at
least a week old and opens a pull request. Shared Python lives in [lib/](lib/).

To release an action, rename `## Unreleased` in its changelog to the new
version in a pull request. When it merges and CI passes on main, the Release
workflow releases every action whose changelog gained a version, each from its
own empty commit on top of main: Dependabot names a pinned commit by the last
tag on it, so two actions must never share one.

## License

[MIT](LICENSE). Use these actions in your own workflows, pinned by commit as above.
