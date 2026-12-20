# `updates`

`updates` rewrites Dependabot pull requests to name the packages in the title
and describe the changes. It replaces titles like 'Bump the "dependencies"
group with 1 update across multiple ecosystems' and a page about Dependabot
with a summary like this:

> **chore(deps): update marked, @types/node and prettier**
>
> Minor and patch releases only.
>
> | Package                                          | Version          | Type  | Used by     |                                                                          |
> | ------------------------------------------------ | ---------------- | ----- | ----------- | ------------------------------------------------------------------------ |
> | [marked](https://github.com/markedjs/marked)     | 18.0.11 → 18.4.1 | Minor | Runtime     | [Changes](https://github.com/markedjs/marked/compare/v18.0.11...v18.4.1) |
> | [prettier](https://github.com/prettier/prettier) | 3.9.10 → 3.10.3  | Minor | Development | [Changes](https://github.com/prettier/prettier/compare/3.9.10...3.10.3)  |

- The title keeps the repository's prefix, such as `build(deps)`. The squash
  commit takes it, so history reads the same way.
- For **Used by**, the action checks the default branch. It identifies
  `Runtime` and `Development` dependencies in `package.json`, `go.mod`,
  `Cargo.toml`, `pyproject.toml` and requirements files. It marks actions
  used in workflows as `CI` and everything else as `Indirect`.
- The first line names major updates and links to their release notes.
  Each package's notes appear in a collapsible section under its name.
  The **Changes** link replaces the commit list.
- The action skips descriptions it already wrote and pull requests that
  Dependabot is rebasing. When Dependabot rewrites a description, the
  action updates it again.

Add `.github/workflows/updates.yml` to your repository.

```yaml
name: Describe updates

on:
  pull_request_target: # zizmor: ignore[dangerous-triggers] -- only trusted default-branch code and API metadata
    types: [opened, reopened, edited, synchronize]

permissions: {}

jobs:
  describe:
    if: >-
      github.event.pull_request.user.login == 'dependabot[bot]' &&
      github.event.pull_request.head.repo.full_name == github.repository
    runs-on: ubuntu-latest
    timeout-minutes: 5
    permissions:
      contents: read
      pull-requests: write
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          ref: ${{ github.sha }}
          persist-credentials: false
      - uses: arocomputer/actions/updates@<commit> # updates/v1.0.0
        with:
          token: ${{ github.token }}
```

The job checks out the default branch to read the manifests. For
`pull_request_target`, `github.sha` refers to the base commit. The job never
checks out or runs the pull request.

The job's token can only read contents and edit pull requests. Its edits
start no workflows, so they don't trigger another run.

GitHub blocks `pull_request_target` in public repositories by default: allow it
for this workflow file with an Actions policy (Settings → Actions → Policies, an
event rule scoped to `.github/workflows/updates.yml`), or the workflow fails to
start.
