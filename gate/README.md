# `gate`

`gate` is the one check a branch requires. Give it the results of the jobs
before it, and it passes only when every one succeeded. A failed or cancelled
job fails it, and so does a skipped one: GitHub counts a skipped required job
as passing, which is how a broken `if:` lets a change merge unchecked.

```yaml
jobs:
  # ... unit, lint ...
  ci:
    if: always()
    needs: [unit, lint]
    runs-on: ubuntu-latest
    permissions: {}
    steps:
      - uses: arocomputer/actions/gate@<commit> # gate/v1.0.0
        with:
          needs: ${{ toJSON(needs) }}
```

Require `ci` in the branch's ruleset and nothing else from the workflow, so
jobs can come and go without a change to the ruleset.

## With `changes`

When [`changes`](../changes/) plans which jobs run, list the jobs it may skip
under `jobs`, one a line as `JOB: PART`. Such a job must succeed when the plan
calls for its part and be skipped when it doesn't; both a skip against the plan
and a run against it fail. `JOB: !PART` is the reverse, for a job that stands
in when the part is skipped. The job that runs `changes` must be named
`changes`, give its `plan` output, and be in `needs`:

```yaml
  ci:
    if: always()
    needs: [changes, go, rust, docs, lint]
    runs-on: ubuntu-latest
    permissions: {}
    steps:
      - uses: arocomputer/actions/gate@<commit> # gate/v1.0.0
        with:
          needs: ${{ toJSON(needs) }}
          jobs: |
            go: go
            rust: rust
            docs: !go
```

`lint` isn't listed, so it must always succeed. If `changes` fails there is no
plan, and every job is expected to have succeeded. A part the plan doesn't
have fails the gate, so a misspelled name can't pass as a planned skip.
