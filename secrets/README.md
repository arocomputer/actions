# `secrets`

Check out with `fetch-depth: 0` so Gitleaks scans every commit. On a Linux
x64 runner, `secrets` runs the version pinned in [tools.json](../tools.json)
with Gitleaks' built-in rules.

The repository can't turn off detection. A `.gitleaksignore` fails the scan.
Gitleaks ignores inline allow comments.

To accept a finding that isn't a secret, such as a public key or test fixture,
copy its `commit:file:rule:line` fingerprint from the failed scan's report
into the file named by `allow`. List one fingerprint per line and use `#` for
comments. Each entry accepts that one finding, so a new secret still fails.

```yaml
- uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
  with:
    fetch-depth: 0
    persist-credentials: false
- uses: arocomputer/actions/secrets@<commit> # secrets/v1.0.0
  with:
    allow: .github/secrets.allow # optional
```
