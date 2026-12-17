# Working with Aro's actions

This repository holds the composite GitHub Actions every Aro repository
shares. `CLAUDE.md` is a symlink to this file. The [README](README.md) lists
the actions, which ones a repository needs and how versions work; each action's
folder has a README with its inputs and a workflow to copy. Read them alongside
this.

Who uses what: arocomputer/www, ask, ai, diffuse, update, homebrew-tap and this
repository itself. Fischer's personal repositories use
[fschrhunt/actions](https://github.com/fschrhunt/actions), a separate copy:
never point a personal repository here, or an Aro one there.

## Setting up a repository

Copy the workflows from [arocomputer/ask](https://github.com/arocomputer/ask/tree/main/.github/workflows),
which uses every action, and change only what's the repository's own:

| File                                         | Holds                                            | Change                                                                                                                  |
| -------------------------------------------- | ------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------- |
| `.github/workflows/guard.yml`                | `lint` and `secrets`                             | Nothing. Keep the job names **Lint workflows** and **Scan for secrets**: the org's Guard ruleset requires them by name. |
| `.github/workflows/updates.yml`              | `updates`                                        | Nothing.                                                                                                                |
| `.github/workflows/labels.yml`, `triage.yml` | `labels`, `triage`                               | Nothing.                                                                                                                |
| `.github/labels.json`                        | The repository's areas, platforms and path rules | Areas from its real folders: a few lowercase words, each with a description and path globs that match files.            |
| `.github/workflows/report.yml`               | `report`                                         | The `workflows:` list: the names of workflows that run on `main`.                                                       |
| `.github/secrets.allow`                      | Findings the secret scan accepts                 | Only if the scan flags something that is checked and not a secret.                                                      |
| `.github/dependabot.yml`                     | Pin updates                                      | Include `github-actions`, put every entry in one group, and give each `labels: [dependencies]`.                         |

Then:

1. Pin each `uses:` to the latest release's commit:
   `gh api repos/arocomputer/actions/releases/latest -q .tag_name` names it and
   `gh api repos/arocomputer/actions/commits/<tag> -q .sha` gives the commit,
   written as `arocomputer/actions/NAME@<sha> # <tag>`. Every action in a
   repository pins the same release. Never pin a branch or a bare tag. Put every
   ecosystem in `dependabot.yml` in one group (a multi-ecosystem group when
   there are several, as the README shows), so each week brings one pull request
   for everything.
2. Run the secret scan over the whole history before adding `guard.yml`. Every
   finding is a real secret to rotate and remove, or a checked public value whose
   fingerprint goes in `.github/secrets.allow`.
3. Run actionlint and zizmor on the workflows, as `lint` will.
4. After the pull request merges, `Labels` runs and creates the labels. Add the
   repository to the Guard ruleset's list in the org settings once its
   `guard.yml` has passed on `main`.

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
  repository, from the `Automations` environment, which only `main` can use:
  `docs`, and `release/formula` into arocomputer/homebrew-tap.
- No dependency caches in release jobs: a release builds from a clean slate.

## Changing an action

Each action is a folder: `action.yml` (a composite action), the script it runs,
`test_*.py` beside it, and a README. Release actions share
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
  `## Unreleased` in CHANGELOG.md saying what changed for someone using it.
- Inputs, outputs and behavior are a contract once released. Changing one that
  workflows rely on is a major version; prefer adding an input with the old
  behavior as its default.

A merged change reaches no one until it's released. To release, rename
`## Unreleased` to `## vX.Y.Z` in a pull request, choosing the number by the
README's rules; when it merges and CI passes on main, the Release workflow tags
and publishes it. Repositories get it through Dependabot's next weekly run; when
it fixes something urgent, bump their pins yourself. If the fix applies to an
action fschrhunt/actions also has, make the same fix there.

## Adding an action

Add it only once a second repository needs it. Give it a folder with
`action.yml`, its script and tests, and a README with its inputs and a workflow
to copy; a row in the root README's table, and a line in "Which ones an Aro
repository needs" saying when to use it; and a changelog line. CI finds the
tests on its own. A new action is a minor version.
