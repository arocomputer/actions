# `labels`

`labels` syncs your repository's labels with the shared set in
[set.json](set.json). Each shared label has its own saturated color so you
can tell them apart in light and dark modes.

Aro's five strong colors carry the labels that matter most:

| Label                | Color                 |
| -------------------- | --------------------- |
| `bug`                | orange `f74d10`       |
| `enhancement`        | blue `0239d2`         |
| `security`           | salmon `e88873`       |
| `status: needs info` | yellow `faae11`       |
| `good first issue`   | lime `dce64b`         |
| `breaking`           | red `d1242f`          |
| `status: blocked`    | rust `9a3412`         |
| `status: ready`      | green `1a7f37`        |
| `help wanted`        | aqua `2dd4bf`         |
| `documentation`      | sky `0ea5e9`          |
| `dependencies`       | purple `8250df`       |
| `ci`                 | steel `3d5a80`        |
| `area: NAME`         | each its own, in turn |
| `platform: NAME`     | each platform its own |

The action assigns area colors in the order `labels.json` lists the areas.
The palette is pink, cyan, mint, olive, lilac, teal, apricot and violet.
You can set an area's `color` to override the palette. macOS, Linux, Windows,
iOS and Android each have the same color across repositories.

To label areas by client in a repository with multiple clients, prefix each
area name with one lowercase word, a colon and a space. The action uses
the name as written. For example, `"go: protocols"` becomes `go: protocols`
without the extra prefix in `area: go: protocols`.

For any other name, set the area's `"label"`. The entry `"fixtures": {"label":
"fixtures", ...}` becomes `fixtures`. For platforms, use `"platforms":
{"macOS": {"label": "mac"}}`. The action renames the label it had before, so
issues keep it.

Add your repository's areas, platforms and path rules in `.github/labels.json`:

```json
{
  "areas": {
    "tui": {
      "description": "The terminal interface",
      "paths": ["internal/tui/**"]
    },
    "git": {
      "description": "Reading diffs and history",
      "paths": ["internal/git/**"]
    }
  },
  "platforms": ["macOS", "Linux"],
  "paths": { "security": ["internal/auth/**"] }
}
```

Each run creates missing labels and fixes colors and descriptions. It renames
labels in place so issues keep them. For example, `github_actions` becomes
`ci` and `area:x` becomes `area: x`.

The action deletes retired labels such as `wontfix` and Dependabot's language
labels unless an open issue or pull request still uses them. It leaves
unknown labels alone.

```yaml
on:
  push:
    branches: [main]
    paths: [.github/labels.json, .github/workflows/labels.yml]
  schedule:
    - cron: "17 6 * * 1" # weekly: retires labels once nothing open uses them
  workflow_dispatch:
jobs:
  sync:
    runs-on: ubuntu-latest
    permissions:
      issues: write
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          persist-credentials: false
      - uses: arocomputer/actions/labels@<commit> # labels/v1.0.0
        with:
          token: ${{ github.token }}
```

Besides `token`, the action accepts these inputs:

- `config` names the label file. It defaults to `.github/labels.json`.
- Use `set` to supply your own labels in the format of [set.json](set.json).
- Set `dry-run` to `"true"` to print the changes without applying them.
