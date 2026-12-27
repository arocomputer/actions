# `changes`

`changes` decides which parts of a repository a change calls for checking, so
a workflow can skip the jobs of the rest: in a repository with a Go and a Rust
client, a change to the Rust one starts no Go runner. It reads the changed
paths from GitHub, so it needs no checkout.

Give it rules, one a line, as `PARTS: PATTERN PATTERN ...`:

- A changed path follows the first rule with a pattern that matches it.
- `PARTS` is one or more names of your choosing, `all` for every part, or
  `none`.
- In a pattern, `*` matches any run of characters, `/` included, so `go/*`
  covers the whole folder.
- A `#` at the start of a line or after a space starts a comment.
- A path no rule matches calls for every part. A new folder is checked until a
  rule says which part it belongs to.

A run by hand, a push of a new branch, a force push, a change too large for GitHub to list
(3,000 files in a pull request, 300 in a push) and a failed lookup call for
every part too.

The `plan` output is JSON, such as `{"go":true,"rust":false}`. Skip a job with
`fromJSON`, and let [`gate`](../gate/) be the required check, so a skipped job
passes only when the plan skipped it:

```yaml
jobs:
  changes:
    runs-on: ubuntu-latest
    permissions:
      pull-requests: read
    outputs:
      plan: ${{ steps.plan.outputs.plan }}
    steps:
      - id: plan
        uses: arocomputer/actions/changes@<commit> # changes/v1.0.0
        with:
          rules: |
            all: README.md docs/*.md fixtures/* .github/workflows/ci.yml
            go: go/* bench/go/*
            rust: rust/* bench/rust/*
            none: *.md .github/*

  go:
    needs: changes
    if: fromJSON(needs.changes.outputs.plan).go
    runs-on: ubuntu-latest
    steps:
      - run: ./x go

  rust:
    needs: changes
    if: fromJSON(needs.changes.outputs.plan).rust
    runs-on: ubuntu-latest
    steps:
      - run: ./x rust

  ci:
    if: always()
    needs: [changes, go, rust]
    runs-on: ubuntu-latest
    steps:
      - uses: arocomputer/actions/gate@<commit> # gate/v1.0.0
        with:
          needs: ${{ toJSON(needs) }}
          jobs: |
            go: go
            rust: rust
```

Don't put path filters on the workflow itself: a required check that never
starts never passes.
