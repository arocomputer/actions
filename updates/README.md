# `updates`

Gives each Dependabot pull request a title and description that say what it
updates. Instead of "Bump the "dependencies" group with 1 update across multiple
ecosystems" and a page about Dependabot itself, a pull request reads:

> **chore(deps): update marked, @types/node and prettier**
>
> Minor and patch releases only.
>
> | Package                                          | Version          | Type  | Used by     |                                                                          |
> | ------------------------------------------------ | ---------------- | ----- | ----------- | ------------------------------------------------------------------------ |
> | [marked](https://github.com/markedjs/marked)     | 18.0.11 → 18.4.1 | Minor | Runtime     | [Changes](https://github.com/markedjs/marked/compare/v18.0.11...v18.4.1) |
> | [prettier](https://github.com/prettier/prettier) | 3.9.10 → 3.10.3  | Minor | Development | [Changes](https://github.com/prettier/prettier/compare/3.9.10...3.10.3)  |

- The title names the packages and keeps the repository's own prefix, such as
  `build(deps)`. The squash commit takes it, so history reads the same way.
- **Used by** comes from the default branch: `Runtime` and `Development` from
  every `package.json`, `go.mod`, `Cargo.toml`, `pyproject.toml` and requirements file, `CI` for actions its
  workflows use, and `Indirect` for anything else.
- A major update is named in the first line, with a link to its release
  notes. Each package's release notes stay, in one fold under its name, without the
  commit list, which **Changes** links to.
- A description it already wrote is left alone, and so is one Dependabot is
  rebasing. When Dependabot rewrites its description, it's described again.

Add `.github/workflows/updates.yml` to a repository:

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

It checks out the default branch (`github.sha` is the base for
`pull_request_target`) to read the manifests, and never checks out or runs the
pull request. The job's token can only read contents and edit pull requests, and
its edits start no workflows, so its own rewrite doesn't run it again.

GitHub blocks `pull_request_target` in public repositories by default: allow it
for this workflow file with an Actions policy (Settings → Actions → Policies, an
event rule scoped to `.github/workflows/updates.yml`), or the workflow fails to
start.
