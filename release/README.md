# `release`

Four actions for the parts every release shares. The repository keeps what's
its own: how it tags, builds and tests, and how its formula installs.

- **`release/check`** checks a tag before anything is built: `vX.Y.Z` (or
  `vX.Y.Z-suffix` for a pre-release), a nonempty `## vX.Y.Z` changelog section,
  CI passed on main, and where the tag sits. `mode: on-main` is for a tag on
  main; `mode: release-commit` is for a tag on one commit on top of main that
  only adds its notes to the changelog. Check out with `fetch-depth: 0`.
- **`release/notes`** writes the tag's changelog section to a file. Anything
  after the tag in the heading, such as a date, is ignored.
- **`release/publish`** creates the GitHub release with the files and notes; a
  tag with a suffix becomes a pre-release.
- **`release/formula`** commits a formula the repository generated to
  `Formula/NAME.rb` in a tap, only while the tag is the latest stable release.
  Run it in a concurrency group.

```yaml
check:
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
  permissions:
    contents: write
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
formula:
  needs: release
  concurrency:
    group: homebrew-formula
  steps:
    - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
      with:
        persist-credentials: false
    - run: .github/release/formula.sh "$TAG" > tool.rb # the repository's own formula
    - uses: arocomputer/actions/release/formula@<commit> # release/formula/v1.0.0
      with:
        tag: ${{ github.ref_name }}
        formula: tool.rb
        tap: arocomputer/homebrew-tap
        name: tool
        token: ${{ secrets.BOT_TOKEN }}
```
