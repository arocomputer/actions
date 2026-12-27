# Aro's actions

Aro repositories share these GitHub Actions for checks, labels, failure
reports and releases. You can use all but `docs` in any repository.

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
| [`changes`](changes/)         | Plans which jobs a change calls for, so the rest are skipped     |
| [`gate`](gate/)               | The one required check: every job passed, or was skipped by plan |
| [`bun`](bun/)                 | Installs Bun at the repository's version, checked by SHA-256     |

Each action does one job. Its README explains what it does, lists its inputs
and shows a workflow to copy. The release actions handle checks, release
notes, publishing and Homebrew updates. Each repository keeps its own build,
formula and tests.

## Using them

Each action's release tags include its path and version, as in `lint/v1.2.0`
and `release/notes/v1.0.0`. Pin each action to the commit of its latest
release and put the tag in a comment.

```yaml
- uses: arocomputer/actions/lint@<commit> # lint/v1.2.0
```

This prints an action's latest commit and tag:

```sh
git ls-remote --tags --sort=-v:refname https://github.com/arocomputer/actions 'lint/v*' | head -1
```

Dependabot updates pins only to tags with the same action path. For example,
it can update `lint/v1.2.0` to `lint/v1.3.0` but never to another action's tag.

Group all updates, including these actions, in one weekly pull request.
`updates` names the dependencies in the title. For multiple ecosystems, use
one multi-ecosystem group.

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

The actions run on Linux x64 runners; `bun` also runs on Linux arm64 and
macOS. `lint` and `secrets` need nothing else; the Python actions use the
runner's own Python 3 and `gh`.

## Which ones an Aro repository needs

| Every repository                                                        | When                                                                                                                  |
| ----------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------- |
| [`lint`](lint/) and [`secrets`](secrets/) in `guard.yml`                | Always. Their checks, `workflows` and `secrets`, are required on `main` by the org's Guard ruleset.                   |
| [`updates`](updates/) in `updates.yml`                                  | Always, so Dependabot's pull requests say what they update.                                                           |
| [`labels`](labels/) and [`triage`](triage/), with `.github/labels.json` | Always: one label set, applied as issues and pull requests arrive.                                                    |
| [`report`](report/) in `report.yml`                                     | When a workflow runs on `main` or a release tag (CI, deploys, releases) and its failures should open an issue.        |
| [`gate`](gate/) as CI's last job, named `ci`                            | Always: the default branch requires `ci` alone, so jobs can change without a ruleset change.                         |

| Some repositories                               | When                                                                                                             |
| ----------------------------------------------- | ---------------------------------------------------------------------------------------------------------------- |
| [`docs`](docs/)                                 | The product's docs and changelog appear on aro.computer.                                                         |
| [`skills`](skills/)                             | It copies shared skills into `.agents/skills/`, pinned in `.agents/skills.json`.                                 |
| [`changes`](changes/)                           | CI has jobs that only part of the repository needs: a second language, a slow platform, a release build.        |
| [`bun`](bun/)                                   | A job runs Bun.                                                                                                  |
| [`release/prepare`, `tag`, `check`, `notes`, `publish`, `status`](release/) | The repository publishes GitHub releases from `vX.Y.Z` tags.                                                     |
| [`release/npm`](release/)                       | Its releases publish a package to npm.                                                                           |
| [`release/formula`](release/)                   | Its releases install with Homebrew from [arocomputer/homebrew-tap](https://github.com/arocomputer/homebrew-tap). |

[arocomputer/ask](https://github.com/arocomputer/ask/tree/HEAD/.github/workflows)
uses every action. You can copy its workflows. Agents setting up or changing
a repository should read [AGENTS.md](AGENTS.md) first.

## Versions

Each action has its own version. The `CHANGELOG.md` in its folder lists what
changed in each release. An action gets a new release only when it changes,
so you only update pins for actions that changed.

- **Major** releases such as v2.0.0 change or remove an input, output or
  behavior that workflows rely on. The changelog explains how to update
  your workflow.
- **Minor** releases such as v1.1.0 add an action, input or behavior without
  changing existing behavior.
- **Patch** releases such as v1.0.1 fix a problem or update a tool.

Once published, a version's tag and notes never change. There is no moving
`lint/v1` tag. The tags `v1.0.0` to `v1.1.1` each covered all actions. Pins to
those tags still work.

## Working on them

```sh
./x hooks     # once per clone: the pre-commit hook
./x test      # every action's tests
./x lint      # actionlint and zizmor, as lint runs them
./x secrets   # Gitleaks over the whole history
./x versions  # every action changed since its last release has a changelog line
./x check     # all four; CI runs the same
```

[tools.json](tools.json) lists the pinned versions and checksums for the tools
that `lint` and `secrets` download. The weekly Tools workflow opens a pull
request to update them to releases at least a week old. Shared Python code is
in [lib/](lib/).

To release an action, rename `## Unreleased` in its changelog to the new
version in a pull request. Once the pull request merges and CI passes on
main, the Release workflow releases each action with a new changelog version.

Each release gets its own empty commit on top of main. Dependabot identifies
a pinned commit by its last tag, so two actions must never share a release
commit.

## License

[MIT](LICENSE). Use these actions in your own workflows, pinned by commit as above.
