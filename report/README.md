# `report`

Keeps one issue open per watched workflow that's failing on the default branch,
naming the jobs and steps that failed, updates it on repeat failures and closes it,
with a link to the run that fixed it, when the workflow passes. Pull
request runs, forks, cancellations and superseded runs change nothing. It reads
run metadata only.

A failed release (a push of a `vX.Y.Z` tag) gets its own issue, which stays open
until a release succeeds; `main` passing doesn't close it.

```yaml
on:
  workflow_run: # zizmor: ignore[dangerous-triggers] -- only trusted default-branch code and API metadata
    workflows: [ci, release]
    types: [completed]
permissions: {}
jobs:
  report:
    runs-on: ubuntu-latest
    permissions:
      actions: read
      contents: read # only needed in a private repository
      issues: write
    steps:
      - uses: arocomputer/actions/report@<commit> # report/v1.0.0
        with:
          token: ${{ github.token }}
```
