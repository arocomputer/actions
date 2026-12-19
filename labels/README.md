# `labels`

Keeps a repository's labels in line with one shared set, where every label has
its own saturated color, so labels tell apart at a glance in light and dark.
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

Areas take the next color from the set's area palette (pink, cyan, mint, olive,
lilac, teal, apricot, violet) in the order `labels.json` lists them, or the
`color` an area gives. macOS, Linux, Windows, iOS and Android each have one
color everywhere.

An area named with a prefix of its own is its label as written, so a repository
with more than one client can label by client: `"go: protocols"` becomes
`go: protocols`, not `area: go: protocols`. The prefix is one lowercase word
followed by a colon and a space.

For any other name, give the area its exact `"label"`: `"fixtures": {"label":
"fixtures", ...}` becomes `fixtures`. Platforms can too, as `"platforms":
{"macOS": {"label": "mac"}}`. The label it had before is renamed, so issues keep it.

The set lives in [set.json](set.json). Another project can bring its own in the
same shape with the `set` input. A repository adds its own
areas, platforms and path rules in `.github/labels.json`:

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

Each run creates what's missing and fixes colors and descriptions. It renames
old names in place, so issues keep them (`github_actions` becomes `ci`,
`area:x` becomes `area: x`), and deletes retired ones such as `wontfix` or
Dependabot's language labels, but never a label still on an open issue or pull
request. Labels it doesn't know are left alone.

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

Inputs besides `token`:

- `config`: the repository's label file, `.github/labels.json` by default.
- `set`: a label set of your own, in [set.json](set.json)'s shape, instead of Aro's.
- `dry-run`: `"true"` prints what would change and changes nothing.
