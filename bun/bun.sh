#!/bin/sh
# Installs Bun at VERSION, or the version VERSION_FILE names, from Bun's own
# GitHub release: downloads the archive for this runner, checks it against the
# release's SHASUMS256.txt, and puts bun on PATH for the steps that follow.
# The checksum catches a damaged or swapped download, not a release that was
# itself replaced. Linux and macOS, x64 and arm64.
set -eu
version=${VERSION:-$(cat "$VERSION_FILE")}
version=${version#bun-}
version=${version#v}
# The version becomes part of the download address, so nothing but a version may pass.
printf '%s\n' "$version" | grep -Eqx '[0-9]+\.[0-9]+\.[0-9]+(-[0-9A-Za-z.]+)?' ||
  { echo "Expected a Bun version such as 1.2.3, not $version." >&2; exit 1; }
case "$RUNNER_OS-$RUNNER_ARCH" in
  Linux-X64) asset=bun-linux-x64 ;;
  Linux-ARM64) asset=bun-linux-aarch64 ;;
  macOS-X64) asset=bun-darwin-x64 ;;
  macOS-ARM64) asset=bun-darwin-aarch64 ;;
  *) echo "bun installs on Linux and macOS runners, not $RUNNER_OS $RUNNER_ARCH." >&2; exit 1 ;;
esac
dir=$RUNNER_TEMP/bun
release=https://github.com/oven-sh/bun/releases/download/bun-v$version
mkdir -p "$dir"
cd "$dir"
curl --fail --silent --show-error --location --retry 3 --remote-name "$release/$asset.zip" --remote-name "$release/SHASUMS256.txt"
want=$(awk -v file="$asset.zip" '$2 == file { print $1 }' SHASUMS256.txt)
if command -v sha256sum > /dev/null; then
  have=$(sha256sum "$asset.zip" | cut -d' ' -f1)
else
  have=$(shasum -a 256 "$asset.zip" | cut -d' ' -f1)
fi
# One line for the archive, and it must be a whole SHA-256.
printf '%s\n' "$want" | grep -Eqx '[0-9a-f]{64}' && [ "$have" = "$want" ] ||
  { echo "$asset.zip doesn't match the release's SHASUMS256.txt." >&2; exit 1; }
unzip -q -o "$asset.zip"
mkdir -p bin
mv "$asset/bun" bin/bun
chmod +x bin/bun
ln -sf bun bin/bunx
rm -r "$asset" "$asset.zip" SHASUMS256.txt
echo "$dir/bin" >> "$GITHUB_PATH"
[ "$(bin/bun --version)" = "$version" ] || { echo "The archive holds Bun $(bin/bun --version), not $version." >&2; exit 1; }
echo "Installed Bun $version"
