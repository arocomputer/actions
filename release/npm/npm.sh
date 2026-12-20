#!/bin/sh
# Publishes a package tarball to npm by trusted publishing, so the workflow needs
# no npm token: npm trusts the workflow file and environment named in the
# package's settings, and attaches provenance. The tarball must hold the tag's
# version, which is the tag without any folders it sits under (ts/v1.2.0 is
# 1.2.0). A pre-release (vX.Y.Z-suffix) goes under "next", leaving "latest" alone.
# Rerunning is safe: if npm already serves these exact bytes it stops there, and
# if it serves different ones under that version it fails. After publishing it
# waits until npm serves the same bytes, up to five minutes: npm accepts a
# version before it serves it. NPM_POLL is the seconds between looks, 10 unless set.
# usage: npm.sh TAG TARBALL
set -eu
fail() { echo "$*" >&2; exit 1; }
[ "$#" -eq 2 ] || fail 'usage: npm.sh TAG TARBALL'
tag=${1##*/} tarball=$2
[ -f "$tarball" ] || fail "No tarball at $tarball."
# An absolute path, so npm can't read dist/x.tgz as a GitHub shorthand.
tarball="$(cd "$(dirname "$tarball")" && pwd)/$(basename "$tarball")"
npm=$(npm --version)
node -e 'const [a, b, c] = process.argv[1].split(".").map(Number); process.exit(a > 11 || a === 11 && (b > 5 || b === 5 && c >= 1) ? 0 : 1)' "$npm" ||
  fail "npm $npm is too old for trusted publishing; it needs 11.5.1 or later (Node 24 ships one)."
manifest=$(tar -xOzf "$tarball" package/package.json)
name=$(printf '%s' "$manifest" | node -p 'JSON.parse(require("fs").readFileSync(0)).name')
version=$(printf '%s' "$manifest" | node -p 'JSON.parse(require("fs").readFileSync(0)).version')
[ "$version" = "${tag#v}" ] || fail "$tarball holds $name@$version, not the release's ${tag#v}."
case $tag in *-*) dist=next ;; *) dist=latest ;; esac
want="sha512-$(openssl dgst -sha512 -binary "$tarball" | openssl base64 -A)"
served() { npm view "$name@$version" dist.integrity 2> /dev/null || true; }
got=$(served)
if [ -n "$got" ]; then
  [ "$got" = "$want" ] || fail "npm already has $name@$version with other contents ($got)."
  echo "npm already serves this $name@$version."
  exit 0
fi
npm publish --ignore-scripts --access public --tag "$dist" "$tarball"
looks=0
while got=$(served); [ -z "$got" ] && [ "$looks" -lt 30 ]; do
  looks=$((looks + 1))
  sleep "${NPM_POLL:-10}"
done
[ "$got" = "$want" ] || fail "npm serves '${got:-nothing}' for $name@$version, not the published $want."
echo "Published $name@$version under $dist."
