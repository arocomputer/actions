# `release`

These eight actions prepare, tag, check and publish a release. Your repository
defines how to build and test the release and how its formula installs.

## Releasing a version

1. **Choose the version.** Run `gh workflow run release.yml -f tag=vX.Y.Z`
   or open Actions on GitHub, select release, choose **Run workflow** and
   enter the version. The workflow opens a pull request with the changelog's
   Unreleased notes under that version.
2. **Merge the pull request.** Once CI passes on main, the workflow tags,
   checks and builds the release.
3. **Approve the release.** After the build, follow the link in the pull
   request comment to approve the run. The comment then says where to get
   the release or what failed.

To include changes merged after the pull request opened, repeat the first
step with the same version. If tagging fails, rerun the failed workflow.

If CI cancels the release commit's run when a newer commit arrives, the
workflow tags the newer commit once CI passes.

## The actions

`release.yml` runs three times. It opens the pull request, tags the release
after CI passes on main, then runs on the tag to check, build and publish.

- **`release/prepare`** opens the release pull request. It moves the changelog's
  `## Unreleased` notes under `## vX.Y.Z · DATE`. Use `manifest` to name the
  `package.json` whose version to set. Pass the bot's `BOT_TOKEN` as `token`
  so the push triggers CI on the pull request.
- **`release/tag`** tags the checked-out main commit with the newest version
  in its changelog if CI passed and the version has no tag yet. Check out
  with `fetch-depth: 0`. Use a bot's `token` because a tag pushed with the
  job's own token starts no workflow.

  Use `also` to add tags to the same commit, such as `go/{tag}` for a Go
  module in a subfolder. Use `name` to put the release tag under a folder too.
  For a repository with multiple clients, `ts/{tag}` with `also: go/{tag}`
  creates `ts/vX.Y.Z` and `go/vX.Y.Z` without a bare version tag. In that
  case, trigger the release workflow on `ts/v*`. The other release actions
  accept the full tag and read the version after the folder.

  To release each client on its own, see
  [one changelog for several clients](#one-changelog-for-several-clients).
- **`release/check`** checks the tag before the build. The version must match
  `vX.Y.Z` or, for a pre-release, `vX.Y.Z-suffix`. The action checks that the
  changelog has a nonempty `## vX.Y.Z` section and that CI passed on main.
  Check out with `fetch-depth: 0`.

  Use `mode: on-main` for a tag on main. Use `mode: release-commit` for a tag
  one commit ahead of main when that commit only adds the release notes to
  the changelog.
- **`release/notes`** writes the tag's changelog section to a file. It ignores
  anything after the tag in the heading, such as a date.
- **`release/publish`** creates the GitHub release with the files and notes.
  A tag with a suffix becomes a pre-release. Set `latest` to `"true"` or
  `"false"` to keep GitHub's "Latest" mark on one client of several.
- **`release/status`** updates one comment on the release pull request. After
  the build, `state: ready` mentions whoever merged the pull request and links
  to the run that needs approval. At the end, `state: done` says where to get
  the release or which jobs failed.

  Use `links` to list other places to get the release, one `NAME URL` per
  line. The action fills in `{tag}` and `{version}`. Use `continue-on-error`
  so a failed status job doesn't fail the release.
- **`release/npm`** publishes the tarball from `npm pack` to npm using
  [trusted publishing](https://docs.npmjs.com/trusted-publishers). npm
  attaches provenance. The job needs `id-token: write` and the environment
  the package's trusted publisher names. It needs no npm token.

  The tarball's version must match the tag's version. The action publishes
  pre-releases under `next`. You can rerun it safely. If npm already serves
  the same bytes, the action stops. If the bytes differ, it fails. After
  publishing, it waits up to five minutes for npm to serve the version.
- **`release/formula`** commits the formula your repository generates to
  `Formula/NAME.rb` in a tap. It checks that the tag is the latest stable
  release before committing and again just before pushing.

```yaml
on:
  workflow_dispatch:
    inputs:
      tag: { description: 'Version to release, such as v1.2.0', required: true, type: string }
  workflow_run: # zizmor: ignore[dangerous-triggers] -- runs only after CI passed on a push to main, on main's own commit
    workflows: [ci]
    types: [completed]
    branches: [main]
  push:
    tags: ['v*']
prepare:
  if: github.event_name == 'workflow_dispatch'
  environment:
    name: Automations
    deployment: false
  permissions:
    contents: read
  steps:
    - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
      with:
        persist-credentials: false
    - uses: arocomputer/actions/release/prepare@<commit> # release/prepare/v1.0.0
      with:
        tag: ${{ inputs.tag }}
        token: ${{ secrets.BOT_TOKEN }}
tag:
  if: >-
    github.event_name == 'workflow_run' &&
    github.event.workflow_run.conclusion == 'success' &&
    github.event.workflow_run.event == 'push' &&
    github.event.workflow_run.head_branch == 'main' &&
    github.event.workflow_run.head_repository.full_name == github.repository
  environment:
    name: Automations
    deployment: false
  permissions:
    actions: read
    contents: read
  steps:
    - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
      with:
        ref: ${{ github.event.workflow_run.head_sha }}
        fetch-depth: 0
        persist-credentials: false
    - uses: arocomputer/actions/release/tag@<commit> # release/tag/v2.0.0
      with:
        token: ${{ secrets.BOT_TOKEN }}
check:
  if: github.event_name == 'push'
  steps:
    - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
      with:
        fetch-depth: 0
        persist-credentials: false
    - uses: arocomputer/actions/release/check@<commit> # release/check/v1.0.0
      with:
        tag: ${{ github.ref_name }}
        token: ${{ github.token }}
# After the repository's build; here, after check.
ready:
  needs: check
  continue-on-error: true
  permissions:
    actions: read
    pull-requests: write
  steps:
    - uses: arocomputer/actions/release/status@<commit> # release/status/v1.0.0
      with:
        tag: ${{ github.ref_name }}
        state: ready
        token: ${{ github.token }}
done:
  needs: [check, release]
  if: always() && github.event_name == 'push'
  continue-on-error: true
  permissions:
    actions: read
    pull-requests: write
  steps:
    - uses: arocomputer/actions/release/status@<commit> # release/status/v1.0.0
      with:
        tag: ${{ github.ref_name }}
        state: done
        links: |
          npm https://www.npmjs.com/package/tool/v/{version}
        token: ${{ github.token }}
release:
  needs: check
  environment: Release
  permissions:
    contents: write
    id-token: write
  steps:
    # ...the repository's own build, writing dist/...
    - id: notes
      uses: arocomputer/actions/release/notes@<commit> # release/notes/v1.0.0
      with:
        tag: ${{ github.ref_name }}
    - uses: arocomputer/actions/release/publish@<commit> # release/publish/v1.0.0
      with:
        tag: ${{ github.ref_name }}
        files: |
          dist/*.tar.gz
          dist/checksums.txt
        notes: ${{ steps.notes.outputs.file }}
        token: ${{ github.token }}
    # For an npm package: run the job in the environment npm's trusted publisher names.
    - uses: arocomputer/actions/release/npm@<commit> # release/npm/v1.0.0
      with:
        tag: ${{ github.ref_name }}
        tarball: dist/tool-${{ github.ref_name }}.tgz
    # For a Homebrew formula: the repository's own formula, then the tap.
    - run: scripts/release/formula.sh "$TAG" dist/checksums.txt > "$RUNNER_TEMP/tool.rb"
      env:
        TAG: ${{ github.ref_name }}
    - uses: arocomputer/actions/release/formula@<commit> # release/formula/v1.0.0
      with:
        tag: ${{ github.ref_name }}
        formula: ${{ runner.temp }}/tool.rb
        tap: arocomputer/homebrew-tap
        name: tool
        token: ${{ secrets.BOT_TOKEN }}
```

## One changelog for several clients

A repository with more than one client can release each on its own from one
changelog. Head every section with the whole tag:

```md
## go/Unreleased

## ts/Unreleased

## go/v1.2.0 · 2027-02-01

## ts/v2.0.0 · 2027-01-04
```

- Run `release/prepare` with `tag: go/v1.3.0`. It moves only the notes under
  `## go/Unreleased`, to above the newest release and below every Unreleased
  section, and opens the pull request from `release/go/v1.3.0`.
- Run `release/tag` once per client, with `name: go/{tag}` and
  `name: ts/{tag}`. Each tags the newest version under its own folder.
- Trigger the release workflow on both `go/v*` and `ts/v*`. `release/check`,
  `release/notes` and `release/status` take the tag as it is.

A changelog with no heading under a folder works as before: every action
reads the bare `## vX.Y.Z`.
