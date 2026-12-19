# The version format every release action accepts; the scripts here source it.
release_version='v(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)(-[0-9A-Za-z.]+)?'

# Whether $1 is a release tag: vX.Y.Z, or vX.Y.Z-suffix for a pre-release.
is_release() { printf '%s\n' "$1" | grep -Eq "^$release_version\$"; }
