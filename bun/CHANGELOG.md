# Changelog

What changed in `bun`, for someone using it. Its releases are tagged
`bun/vX.Y.Z`; the [README](../README.md#versions) says what each kind of
number means.

## v1.1.0

The release's checksum list must be signed by Bun's release key, so a release whose files were replaced is refused. The runner needs `gpg`, which GitHub's runners have.

## v1.0.0

Installs Bun at the version `.bun-version` names, from Bun's own release and checked against the release's SHA-256 list, without saving a cache.
