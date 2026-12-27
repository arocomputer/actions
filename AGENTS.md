# Working with Aro's actions

This repository holds the composite GitHub Actions every Aro repository
shares. The [README](README.md) lists the actions, which ones a repository
needs and how versions work; each action's folder has a README with its inputs
and a workflow to copy. Read them alongside this.

Who uses them: every Aro repository, this one included, and other repositories
that pin them. To find every pin when you need to bump them by hand, search
GitHub's code for `arocomputer/actions/`.

## Setting up a repository

Copy the workflows from [arocomputer/ask](https://github.com/arocomputer/ask/tree/HEAD/.github/workflows),
which uses every action, and change only what's the repository's own:

| File                                         | Holds                                            | Change                                                                                                                  |
| -------------------------------------------- | ------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------- |
| `.github/workflows/guard.yml`                | `workflows` and `secrets`                        | Nothing. Keep the job names `workflows` and `secrets`: the org's Guard ruleset requires them by name.                  |
| `.github/workflows/updates.yml`              | `updates`                                        | Nothing.                                                                                                                |
| `.github/workflows/labels.yml`, `triage.yml` | `labels`, `triage`                               | Nothing.                                                                                                                |
| `.github/labels.json`                        | The repository's areas, platforms and path rules | Areas from its real folders: a few lowercase words, each with a description and path globs that match files.            |
| `.github/workflows/report.yml`               | `report`                                         | The `workflows:` list: the names of workflows that run on `main` or on a release tag.                                                       |
| `.github/workflows/ci.yml`                   | `plan`, `gate`, `bun`                            | The jobs and the `plan` rules: which paths call for which jobs. Keep the last job's name `ci`.                       |
| `.github/secrets.allow`                      | Findings the secret scan accepts                 | Only if the scan flags something that is checked and not a secret.                                                      |
| `.github/dependabot.yml`                     | Pin updates                                      | Include `github-actions`, put every entry in one group, and give each `labels: [dependencies]`.                         |
| `.githooks/pre-commit`                       | The pre-commit hook                              | Keep the Gitleaks block; add the repository's own fast check of staged files, such as gofmt, below it.                 |

Then:

1. Pin each `uses:` to the commit of its action's latest release and group
   every ecosystem in `dependabot.yml`, as the README's
   [Using them](README.md#using-them) shows. Never pin a branch or a bare tag.
2. Run the secret scan over the whole history before adding `guard.yml`. Every
   finding is a real secret to rotate and remove, or a checked public value whose
   fingerprint goes in `.github/secrets.allow`.
3. Run actionlint and zizmor on the workflows, as `lint` will.
4. After the pull request merges, `labels` runs and creates the labels. Add the
   repository to the Guard ruleset's list in the org settings once its
   `guard.yml` has passed on `main`.

## The `./x` commands

Every repository's `./x` uses the same words for the same things, and has only
the ones it needs: `setup` (once per clone), `check` (what to run before a pull
request), `format`, `types`, `lint`, `test`, `workflows` (actionlint and the
rest over `.github/workflows`) and `package` (build and verify what a release
ships). The scripts behind it live in `scripts/`, not `.github/`.

## Git hooks

Every repository has the same two hooks, plain scripts that Git runs itself.
Copy them from this repository's `.githooks/`, and keep them executable.

- `.githooks/pre-commit` scans staged changes with Gitleaks, so a secret is stopped
  before it's committed rather than after it's pushed, and stops leftover merge
  conflict markers. Below that goes the repository's own check of staged files,
  if it has one, such as gofmt or Prettier. Hooks check and never rewrite files.
  Without Gitleaks the hook only warns: CI's secret scan stays the gate.
- `.githooks/pre-push` runs the compile-level check CI would otherwise fail on:
  `go vet ./...`, the typecheck, or clippy. It must take seconds; tests and
  builds belong in `./x check` and CI. Leave it out when the only such check is
  slow, as in a macOS build.

`./x setup` installs them, once per clone, with
`git config core.hooksPath .githooks`. Keep `.githooks/` at the root:
`.github/` holds what GitHub reads.

## Rules every workflow here follows

- Top-level `permissions: {}`; each job asks only for what it uses.
- Check out with `persist-credentials: false` unless the job pushes with that token.
- `pull_request_target` and `workflow_run` only with code from the default branch:
  read the pull request through the API, never check it out. Mark the trigger with
  `# zizmor: ignore[dangerous-triggers] -- <why it's safe>`.
- GitHub blocks `pull_request_target` in public repositories unless an Actions
  policy allows it. The org's two policies allow it for exactly
  `.github/workflows/triage.yml` and `updates.yml` and keep it blocked for every
  other workflow, so keep those file names. A repository outside the org needs
  the same two policies of its own (Settings → Actions → Policies).
- Tokens: `github.token` wherever it can do the job. `BOT_TOKEN` (the thearobot
  account) only where a push must start other workflows or reach another
  repository, and only from an environment, never as a repository secret:
- Environments are split by what a job may do, the same in every repository:
  - **`Automations`** acts as the bot on `main`: `docs`, `release/prepare`, `release/tag`. Only
    `main` can use it; no approval, since it runs unattended. It holds
    `BOT_TOKEN`. Its jobs set `deployment: false`, so they don't fill the
    repository's deployments with bot runs.
  - **`Release`** puts a version in users' hands: `release/publish`,
    `release/npm`, `release/formula` and any signing. Only release tags (`v*`)
    can use it, and the owner approves it. Keep every publishing step in one job
    there, since approval is per job. It holds its own `BOT_TOKEN` for the tap
    and any signing keys; npm needs no secret.
    This repository's own releases are the exception: they run from `main`
    once a pull request merges, so the merge is the approval, and `Release`
    here allows only `main` and needs no reviewer.
  - **`Production`** deploys a service from `main` (aro.computer's Worker).
- No dependency caches in release jobs: a release builds from a clean slate.

## Changing an action

Each action is a folder: `action.yml` (a composite action), the script it runs,
`test_*.py` beside it, a README and a CHANGELOG.md. Release actions share
`release/test_release.py`. Code more than one action uses lives in `lib/`: the
Python actions import `lib/github.py`, and `lib/tool.sh` installs the tools
pinned in `tools.json`.

- Scripts are Python 3 or POSIX shell, standard library only. They talk to GitHub
  through `gh` via `lib/github.py` (`request` and `pages`), so `GH_TOKEN` is the
  only credential.
- Tools an action downloads are pinned in `tools.json` and checked against a
  SHA-256 before they run. Don't edit a version by hand: the Tools workflow moves
  them, a week after each release, against GitHub's digests.
- Pass inputs to scripts through `env:`, never by interpolating `${{ }}` into `run:`.
- One focused test per behavior. `./x check` runs the tests, actionlint, zizmor
  and Gitleaks, as CI does; CI also runs `labels` and `release/notes` as actions.
- Keep the action's README in step with its behavior, and add a line under
  `## Unreleased` in its CHANGELOG.md saying what changed for someone using it.
  `./x versions` fails until every action you changed has one, counting the
  shared code each runs (`USES` in `.github/versions/versions.py`; add to it
  when an action starts running a file outside its folder).
- Inputs, outputs and behavior are a contract once released. Changing one that
  workflows rely on is a major version; prefer adding an input with the old
  behavior as its default.

A merged change reaches no one until it's released. To release an action,
rename `## Unreleased` to `## vX.Y.Z` in its changelog in a pull request,
choosing the number by the README's rules; when it merges and CI passes on
main, the Release workflow tags `NAME/vX.Y.Z` and publishes it. Several actions
can release from one pull request. Each release gets its own empty commit on
top of main: Dependabot identifies a pinned commit by its last tag, so two
actions must never share one. Repositories get it through Dependabot's next
weekly run; when it fixes something urgent, bump their pins yourself.

## Adding an action

Add it only once a second repository needs it. Give it a folder with
`action.yml`, its script and tests, a README with its inputs and a workflow to
copy, and a `CHANGELOG.md` whose first section is `## v1.0.0`; a row in the
root README's table, and a line in "Which ones an Aro repository needs" saying
when to use it. CI finds the tests on its own, and the Release workflow
releases it as `NAME/v1.0.0` once it merges.

## Optimize

What the `optimize` skill from [Aro's plugins](https://github.com/arocomputer/plugins/tree/main/optimize) needs to know about this repository.

- **Contracts:** a released action's inputs, outputs and behavior.
- **Benchmarks:** none. Count the API calls an action makes.
- **Checks:** `./x check`.
