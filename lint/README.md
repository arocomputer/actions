# `lint`

On a Linux x64 runner, `lint` checks `.github/workflows` with actionlint and
zizmor. actionlint runs ShellCheck on every `run:` script.

`lint` downloads the versions of actionlint and zizmor pinned in
[tools.json](../tools.json) and verifies their checksums. The weekly Tools
workflow updates the pins to releases at least a week old.

```yaml
- uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
  with:
    persist-credentials: false
- uses: arocomputer/actions/lint@<commit> # lint/v1.0.0
  with:
    shellcheck: "true" # false to skip ShellCheck
    min-severity: medium # the lowest zizmor finding that fails
    ignore: "" # actionlint messages to ignore, one regex per line
```
