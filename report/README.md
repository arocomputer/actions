# `report`

`report` opens one issue per watched workflow that fails on the default
branch. It lists the failed jobs and steps and updates the issue on repeat
failures.

When the workflow passes, the action closes the issue with a link to the
successful run. It reads run metadata only. It ignores pull request runs,
forks, cancellations and superseded runs.

A failed workflow on a `vX.Y.Z` tag push gets a separate issue. It stays
open until a release succeeds, even if `main` passes. Tags under a folder,
such as `ts/vX.Y.Z`, get one issue per folder.

```yaml
on:
  workflow_run: # zizmor: ignore[dangerous-triggers] -- only trusted default-branch code and API metadata
    workflows: [ci, release]
    types: [completed]
permissions: {}
jobs:
  report:
    # The action ignores pull request runs, so don't start a runner for them.
    if: github.event.workflow_run.event != 'pull_request'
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
