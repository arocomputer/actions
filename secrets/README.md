# `secrets`

Scans every commit with Gitleaks' built-in rules. The repository can't switch
detection off: a `.gitleaksignore` fails the scan and inline allow comments are
ignored. A finding that isn't a secret, such as a public key or a test fixture,
is accepted by listing its fingerprint (`commit:file:rule:line`, from the
failing scan's report) in a file named by `allow`, one per line, with `#`
comments. Each entry accepts that one finding, so a new secret still fails.
Check out with `fetch-depth: 0`. Gitleaks runs at the version pinned in
[tools.json](../tools.json), on a Linux x64 runner.

```yaml
- uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
  with:
    fetch-depth: 0
    persist-credentials: false
- uses: arocomputer/actions/secrets@<commit> # secrets/v1.0.0
  with:
    allow: .github/secrets.allow # optional
```
