# `skills`

Keeps the skills a repository copies into `.agents/skills/` the same as their
source. Codex, OpenCode, Pi and Cursor read skills from that folder, so a shared
skill has to be copied in. This action makes the copy a pinned dependency
instead of a file someone edits by hand.

- `mode: check` fails a pull request when a copy differs from its source at
  the pinned commit, and names each file.
- `mode: update` looks at each source's newest commit. When a skill you copy
  changed, it copies the new version in, moves the pin and opens a pull
  request, `chore(skills): update writings`. A source that changed only
  elsewhere is left alone.

List the sources in `.agents/skills.json`:

```json
[
  {
    "from": "arocomputer/plugins",
    "at": "<commit>",
    "skills": {
      "writings": "writings/skills/writings",
      "decomment": "decomment/skills/decomment"
    }
  },
  {
    "from": "cursor/plugins",
    "at": "<commit>",
    "skills": {
      "unslop/SKILL.md": "pstack/skills/unslop/SKILL.md",
      "unslop/LICENSE": "pstack/LICENSE"
    }
  }
]
```

Each key is a path under `.agents/skills/`, and each value is where it comes
from in the source repository. A folder is copied whole and may hold nothing
else. A single file is copied alone, so files beside it stay yours.

Check on every pull request, and update on a schedule:

```yaml
# In a pull request job
- uses: actions/checkout@<commit>
- uses: arocomputer/actions/skills@<commit> # skills/v1.0.0
  with:
    token: ${{ github.token }}
```

```yaml
# .github/workflows/skills.yml
name: Update skills

on:
  schedule:
    - cron: "0 9 * * 1"
  workflow_dispatch:

permissions: {}

jobs:
  update:
    runs-on: ubuntu-latest
    permissions:
      contents: write
      pull-requests: write
    steps:
      - uses: actions/checkout@<commit>
      - uses: arocomputer/actions/skills@<commit> # skills/v1.0.0
        with:
          mode: update
          token: ${{ github.token }}
```

The repository must allow GitHub Actions to create pull requests. A pull request
opened with `github.token` doesn't start other workflows, so close and reopen
it, or pass a token of your own, to run CI on it.
