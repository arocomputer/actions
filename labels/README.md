# `labels`

Keeps a repository's labels in line with one shared set, colored by family from
Aro's palette, so the color says what kind of label it is before you read it:

| Family             | Color           | Labels                                             |
| ------------------ | --------------- | -------------------------------------------------- |
| Broken             | orange `f74d10` | `bug`                                              |
| New                | blue `0239d2`   | `enhancement`                                      |
| Docs               | cream `f3ead6`  | `documentation`                                    |
| Risk               | salmon `e88873` | `security`, `breaking`                             |
| Waiting on someone | yellow `faae11` | `status: needs info`, `status: blocked`            |
| Go                 | lime `dce64b`   | `status: ready`, `good first issue`, `help wanted` |
| Upkeep             | bubble `e9e9eb` | `dependencies`, `ci`                               |
| Where              | paper `f1f0ed`  | `area: NAME`, the repository's own                 |
| Platform           | rule `a8a7a2`   | `platform: NAME`, the repository's own             |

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
      - uses: arocomputer/actions/labels@<commit> # v1.0.0
        with:
          token: ${{ github.token }}
```

Inputs besides `token`:

- `config`: the repository's label file, `.github/labels.json` by default.
- `set`: a label set of your own, in [set.json](set.json)'s shape, instead of Aro's.
- `dry-run`: `"true"` prints what would change and changes nothing.
