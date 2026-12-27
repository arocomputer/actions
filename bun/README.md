# `bun`

`bun` installs [Bun](https://bun.com) at the version a file in the repository
names, and puts `bun` and `bunx` on `PATH`. It downloads the archive for the
runner from Bun's own GitHub release and checks it against that release's
signed `SHASUMS256.txt` before running anything from it. The list must carry a
good signature from Bun's release key, kept here as [key.asc](key.asc), so the
action refuses a damaged download and a release whose files were replaced. It
saves no cache: the download takes a second or two, and a cache per pull
request adds up.

It runs on Linux and macOS runners, x64 and arm64, and needs `gpg`, which
GitHub's runners have. If Bun changes its release key, installs fail until
`key.asc` and the fingerprint in `bun.sh` are updated.

```yaml
steps:
  - uses: actions/checkout@<commit>
  - uses: arocomputer/actions/bun@<commit> # bun/v1.0.0
  - run: bun install --frozen-lockfile
```

The version comes from `.bun-version` at the repository's root. Name another
file with `version-file`, or give `version` itself:

```yaml
  - uses: arocomputer/actions/bun@<commit> # bun/v1.0.0
    with:
      version-file: ts/.bun-version
```
