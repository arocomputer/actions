# `triage`

`triage` labels incoming pull requests and issues using `.github/labels.json`
on the default branch. These rules apply by default:

- Pull requests get `area: NAME` for each area whose paths change. A prefixed
  name such as `go: protocols` is its own label. Each matching rule in `paths`
  adds its label. Workflow and Dependabot changes get `ci`. Changes to docs
  alone get `documentation`. A conventional title with `!`, such as
  `feat!: ...`, gets `breaking`. The action skips Dependabot's own pull
  requests because Dependabot's configuration supplies their labels.
- Issues get labels based on the **Area** and **Platform** dropdowns. Give
  the dropdowns the area and platform names as options.
- When an issue's author replies, the action removes `status: needs info`.
  Otherwise it only adds labels and keeps any labels people added.

Use `fields` in `labels.json` to name the form's questions. Use `rules` to
change any part of a rule or set it to `false` to turn it off.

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

The `config` input sets the file path and defaults to `.github/labels.json`.

The action reads the file list and configuration through the API. It never
checks out the pull request, so it's safe on `pull_request_target`.

GitHub blocks that event in public repositories by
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
