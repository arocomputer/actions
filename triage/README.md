# `triage`

Labels as things arrive, from `.github/labels.json` on the default branch:

- A pull request gets `area: NAME` for each area whose paths it changes (or the
  name itself when it has a prefix of its own, such as `go: protocols`), a label
  from `paths` for each that matches, `ci` for workflow and Dependabot changes,
  `documentation` when it only changes docs, and `breaking` for a conventional
  title with `!` (`feat!: ...`). Dependabot's own pull requests are skipped; its
  config labels them.
- An issue gets the areas and platform its form's **Area** and **Platform**
  dropdowns name. Give the dropdowns the area and platform names as options.
- When an issue's author replies, `status: needs info` comes off.

These are defaults. `labels.json` can name the form's questions with `fields`, and
change any part of a rule, or turn it off with `false`, with `rules`:

```json
{
  "fields": { "area": "Component", "platform": "Operating system" },
  "rules": {
    "ci": { "label": "infra", "paths": ["ci/**"] },
    "documentation": { "except": ["CHANGELOG.md", "docs/generated/**"] },
    "breaking": false,
    "needs info": { "label": "waiting" }
  }
}
```

The `config` input says where the file is, `.github/labels.json` by default.

It only adds labels, and never removes one a person added. It reads files and
config through the API and never checks out the pull request, so it's safe on
`pull_request_target`. GitHub blocks that event in public repositories by
default: allow it for this workflow file with an Actions policy (Settings →
Actions → Policies, an event rule scoped to `.github/workflows/triage.yml`), or
the workflow fails to start.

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
      - uses: arocomputer/actions/triage@<commit> # triage/v1.0.0
        with:
          token: ${{ github.token }}
```
