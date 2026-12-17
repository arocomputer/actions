# Working with Aro's actions

This repository holds the composite GitHub Actions every Aro repository
shares. `CLAUDE.md` is a symlink to this file. The [README](README.md) says
what each action does, which ones a repository needs, and has a copy-paste
example for each; read it alongside this.

Who uses what: arocomputer/www, ask, ai, diffuse, update, homebrew-tap and this
repository itself. Fischer's personal repositories use
[fschrhunt/actions](https://github.com/fschrhunt/actions), a separate copy:
never point a personal repository here, or an Aro one there.

## Setting up a repository

Copy the workflows from [arocomputer/ask](https://github.com/arocomputer/ask/tree/main/.github/workflows),
which uses every action, and change only what's the repository's own:

| File | Holds | Change |
| --- | --- | --- |
| `.github/workflows/guard.yml` | `lint` and `secrets` | Nothing. Keep the job names **Lint workflows** and **Scan for secrets**: the org's Guard ruleset requires them by name. |
| `.github/workflows/updates.yml` | `updates` | Nothing. |
| `.github/workflows/labels.yml`, `triage.yml` | `labels`, `triage` | Nothing. |
| `.github/labels.json` | The repository's areas, platforms and path rules | Areas from its real folders: a few lowercase words, each with a description and path globs that match files. |
| `.github/workflows/report.yml` | `report` | The `workflows:` list: the names of workflows that run on `main`. |
| `.github/secrets.allow` | Findings the secret scan accepts | Only if the scan flags something that is checked and not a secret. |
| `.github/dependabot.yml` | Pin updates | Include `github-actions`, and give every entry `labels: [dependencies]`. |

Then:

1. Pin each `uses:` to the current commit: `gh api repos/arocomputer/actions/commits/main -q .sha`,
   written as `arocomputer/actions/NAME@<sha> # main`. Never pin a branch or a tag.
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
- Tokens: `github.token` wherever it can do the job. `BOT_TOKEN` (the thearobot
  account) only where a push must start other workflows or reach another
  repository, from the `Automations` environment, which only `main` can use:
  `docs`, and `release/formula` into arocomputer/homebrew-tap.
- No dependency caches in release jobs: a release builds from a clean slate.

## Changing an action

Each action is a folder: `action.yml` (a composite action), the script it runs,
and `test_*.py` beside it. Release actions share `release/test_release.py`.

- Scripts are Python 3 or POSIX shell, standard library only. They talk to GitHub
  through `gh` via `github.py` (`request` and `pages`), so `GH_TOKEN` is the only
  credential.
- Tools a script downloads (actionlint, zizmor, Gitleaks) are pinned to a version
  and checked against a SHA-256 before they run.
- Pass inputs to scripts through `env:`, never by interpolating `${{ }}` into `run:`.
- One focused test per behavior. Run them all with:

  ```sh
  for d in $(find . -name 'test_*.py' -not -path './.git/*' -exec dirname {} \; | sort -u); do
    (cd "$d" && python3 -m unittest -q)
  done
  ```

- CI runs those tests and checks this repository with its own `./lint` and
  `./secrets`. Keep the README section for the action in step with its behavior.

A merged change reaches the repositories through Dependabot within a week. When
it fixes something urgent, bump the pins yourself. If the fix applies to an
action fschrhunt/actions also has, make the same fix there.

## Adding an action

Add it only once a second repository needs it. Give it a folder with
`action.yml`, its script and tests, a row in the README's table and a section
with a copy-paste example, and a line in "Which ones a repository needs" saying
when to use it. CI finds the tests on its own.
