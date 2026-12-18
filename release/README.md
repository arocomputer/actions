# `release`

Six actions for the parts every release shares. The repository keeps what's
its own: how it builds and tests, and how its formula installs.

A release runs as one workflow, `release.yml`, in two passes. Someone asks for
a version (`gh workflow run release.yml -f tag=vX.Y.Z -f commit=SHA`, or the
repository's `release.sh`); **`release/tag`** checks main and pushes the tag with
the bot's token, and that push starts the workflow again on the tag, which
checks, builds and publishes.

- **`release/tag`** tags the main commit a release was requested for, once it's
  main's head, CI passed on it, the changelog has notes for the tag and the tag
  is new. `also` adds tags on the same commit, such as `go/vX.Y.Z` for a Go
  module in a subfolder. `dry-run: true` checks and tags nothing. It pushes with
  `token`, which must be a bot's (`BOT_TOKEN`): a tag pushed with the job's own
  token starts no workflow.

- **`release/check`** checks a tag before anything is built: `vX.Y.Z` (or
  `vX.Y.Z-suffix` for a pre-release), a nonempty `## vX.Y.Z` changelog section,
  CI passed on main, and where the tag sits. `mode: on-main` is for a tag on
  main; `mode: release-commit` is for a tag on one commit on top of main that
  only adds its notes to the changelog. Check out with `fetch-depth: 0`.
- **`release/notes`** writes the tag's changelog section to a file. Anything
  after the tag in the heading, such as a date, is ignored.
- **`release/publish`** creates the GitHub release with the files and notes; a
  tag with a suffix becomes a pre-release.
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
  push:
    tags: ['v*']
  workflow_dispatch:
    inputs:
      tag: { required: true, type: string }
      commit: { required: true, type: string }
      dry_run: { type: boolean, default: false }
tag:
  if: github.event_name == 'workflow_dispatch'
  environment:
    name: Automations
    deployment: false
  permissions:
    actions: read
    contents: read
  steps:
    - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
      with:
        persist-credentials: false
    - uses: arocomputer/actions/release/tag@<commit> # release/tag/v1.0.0
      with:
        tag: ${{ inputs.tag }}
        commit: ${{ inputs.commit }}
        dry-run: ${{ inputs.dry_run }}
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
        mode: release-commit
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
    - run: .github/release/formula.sh "$TAG" dist/checksums.txt > "$RUNNER_TEMP/tool.rb"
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
