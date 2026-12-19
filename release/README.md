# `release`

Eight actions for the parts every release shares. The repository keeps what's
its own: how it builds and tests, and how its formula installs.

## Releasing a version

1. **Choose the version.** On GitHub, open Actions, then release, then
   **Run workflow**, and type it (or `gh workflow run release.yml -f tag=vX.Y.Z`).
   A pull request opens with the changelog's Unreleased notes under that version.
2. **Merge it.** That's the release: once CI passes on main, the version is
   tagged, checked and built.
3. **Approve it.** Once everything is built, a comment on the pull request links
   the run that waits for you. The comment then says where to get the release, or
   what failed.

To pick up changes merged after the pull request opened, run the first step
again with the same version. If tagging fails, rerun the failed run. If
another commit lands before CI finishes on the release's, and CI cancels
older runs, the version is tagged on that newer commit instead.

## The actions

One workflow, `release.yml`, runs three times: to open the pull request, to tag
it after CI passes on main, and on the tag, where it checks, builds and publishes.

- **`release/prepare`** opens the release's pull request: the changelog's
  `## Unreleased` notes move under `## vX.Y.Z · DATE`, and `manifest` names a
  `package.json` whose version to set. It pushes with `token`, which must be a
  bot's (`BOT_TOKEN`), so CI runs on the pull request.
- **`release/tag`** tags the checked-out main commit with its changelog's newest
  version, if CI passed on it and the version has no tag yet; otherwise it does
  nothing. `also` adds tags on the same commit, such as `go/{tag}` for a Go
  module in a subfolder. `name` puts the release's own tag under a folder too:
  `ts/{tag}` with `also: go/{tag}` tags `ts/vX.Y.Z` and `go/vX.Y.Z` and no
  bare version, for a repository with more than one client. Start the release
  workflow on `ts/v*` then; the other release actions take that tag as it is
  and read the version after the folder. It pushes with `token`, which must be a bot's: a tag
  pushed with the job's own token starts no workflow. Check out with `fetch-depth: 0`.
- **`release/check`** checks a tag before anything is built: `vX.Y.Z` (or
  `vX.Y.Z-suffix` for a pre-release), a nonempty `## vX.Y.Z` changelog section,
  CI passed on main, and where the tag sits. `mode: on-main` is for a tag on
  main; `mode: release-commit` is for a tag on one commit on top of main that
  only adds its notes to the changelog. Check out with `fetch-depth: 0`.
- **`release/notes`** writes the tag's changelog section to a file. Anything
  after the tag in the heading, such as a date, is ignored.
- **`release/publish`** creates the GitHub release with the files and notes; a
  tag with a suffix becomes a pre-release.
- **`release/status`** keeps one comment on the release's pull request. With
  `state: ready`, after the build, it mentions whoever merged it and links the run
  to approve; with `state: done`, after everything else, it says where to get the
  release or which jobs failed. `links` adds places besides the GitHub release, one
  `NAME URL` per line with `{tag}` and `{version}` filled in. Let its jobs fail
  without failing the release (`continue-on-error`).
- **`release/npm`** publishes a package tarball (from `npm pack`) to npm by
  [trusted publishing](https://docs.npmjs.com/trusted-publishers): no npm token,
  and npm attaches provenance. The tarball must hold the tag's version; a
  pre-release goes under `next`. Rerunning is safe: it stops if npm already
  serves those bytes and fails if it serves others. The job needs
  `id-token: write` and the environment the package's trusted publisher names.
- **`release/formula`** commits a formula the repository generated to
  `Formula/NAME.rb` in a tap, only while the tag is the latest stable release,
  checking again just before it pushes.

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
