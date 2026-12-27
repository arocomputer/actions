#!/bin/sh
# Installs Bun at VERSION, or the version VERSION_FILE names, from Bun's own
# GitHub release: downloads the archive for this runner, checks it against the
# release's SHASUMS256.txt, and puts bun on PATH for the steps that follow.
# The list must be signed by Bun's release key, key.asc beside this script, so
# a release someone replaced is refused too. Linux and macOS, x64 and arm64.
set -eu
# The key Bun signs releases with, as its own Dockerfiles name it.
SIGNER=F3DCC08A8572C0749B3E18888EAB4D40A7B22B59
here=$(cd "$(dirname "$0")" && pwd)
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
curl --fail --silent --show-error --location --retry 3 --remote-name "$release/$asset.zip" --remote-name "$release/SHASUMS256.txt.asc"
# gpg writes the signed list only when the signature is good; the status says whose key made it.
mkdir -m 700 keys
gpg --homedir keys --batch --quiet --import "$here/key.asc"
if ! gpg --homedir keys --batch --quiet --status-fd 3 --output SHASUMS256.txt --decrypt SHASUMS256.txt.asc 3> status 2> /dev/null ||
  ! grep -q "^\[GNUPG:\] VALIDSIG .* $SIGNER\$" status; then
  echo "The release's SHASUMS256.txt isn't signed by Bun's key." >&2
  exit 1
fi
want=$(awk -v file="$asset.zip" '$2 == file { print $1 }' SHASUMS256.txt)
if command -v sha256sum > /dev/null; then
  have=$(sha256sum "$asset.zip" | cut -d' ' -f1)
else
  have=$(shasum -a 256 "$asset.zip" | cut -d' ' -f1)
fi
# One line for the archive, and it must be a whole SHA-256.
if ! printf '%s\n' "$want" | grep -Eqx '[0-9a-f]{64}' || [ "$have" != "$want" ]; then
  echo "$asset.zip doesn't match the release's SHASUMS256.txt." >&2
  exit 1
fi
unzip -q -o "$asset.zip"
mkdir -p bin
mv "$asset/bun" bin/bun
chmod +x bin/bun
ln -sf bun bin/bunx
rm -r "$asset" "$asset.zip" SHASUMS256.txt SHASUMS256.txt.asc status keys
echo "$dir/bin" >> "$GITHUB_PATH"
[ "$(bin/bun --version)" = "$version" ] || { echo "The archive holds Bun $(bin/bun --version), not $version." >&2; exit 1; }
echo "Installed Bun $version"
