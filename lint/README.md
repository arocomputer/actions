# `lint`

Runs actionlint (with ShellCheck on every `run:` script) and zizmor over
`.github/workflows`, on a Linux x64 runner. Both are downloaded at the versions
pinned in [tools.json](../tools.json) and checked against its checksums; the
weekly Tools workflow moves them to new releases once they are a week old.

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
