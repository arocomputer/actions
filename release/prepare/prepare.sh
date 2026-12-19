#!/bin/sh
# Opens the pull request that releases a version: it moves the changelog's
# "## Unreleased" notes under "## TAG · DATE", leaves a fresh Unreleased above
# them, and sets MANIFEST's version when one is named (a package.json). Merging
# it is the release: release/tag tags the version once CI passes on main.
# Running it again for the same version rebuilds the branch from the current
# main and keeps the open pull request.
# Run it in a checkout of main with git's identity configured, an origin it can
# push to and GH_TOKEN set.
# usage: prepare.sh TAG CHANGELOG [MANIFEST]
set -eu
fail() { echo "$*" >&2; exit 1; }
[ "$#" -ge 2 ] || fail 'usage: prepare.sh TAG CHANGELOG [MANIFEST]'
tag=$1 changelog=$2 manifest=${3:-}
[ "${GITHUB_REF:-}" = refs/heads/main ] || fail 'Run releases from main.'
printf '%s\n' "$tag" | grep -Eq '^v(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)(-[0-9A-Za-z.]+)?$' ||
  fail "$tag isn't a release tag (vX.Y.Z, or vX.Y.Z-suffix for a pre-release)."
[ -z "$(git ls-remote --tags origin "refs/tags/$tag")" ] || fail "$tag is already released."
awk -v tag="$tag" '/^## / && $2 == tag { found = 1 } END { exit found }' "$changelog" ||
  fail "$changelog already has a $tag section; its pull request has merged."
"$(dirname "$0")/../notes/notes.sh" Unreleased "$changelog" > /dev/null

branch="release/$tag"
git checkout -q -B "$branch"
awk -v heading="## $tag · $(date -u +%Y-%m-%d)" '
  { print }
  /^## / && $2 == "Unreleased" { print ""; print heading }
' "$changelog" > "$changelog.new"
mv "$changelog.new" "$changelog"
git add -- "$changelog"
if [ -n "$manifest" ]; then
  # Only the version changes; npm pkg set would reformat the whole file.
  awk -v version="${tag#v}" '
    !done && sub(/"version": *"[^"]*"/, "\"version\": \"" version "\"") { done = 1 }
    { print }
    END { exit !done }
  ' "$manifest" > "$manifest.new" || fail "$manifest has no version to set."
  mv "$manifest.new" "$manifest"
  git add -- "$manifest"
fi
git commit -qm "release: $tag"
git push -q --force origin "HEAD:refs/heads/$branch"
if [ -z "$(gh pr list --head "$branch" --state open --json number -q '.[].number')" ]; then
  gh pr create --base main --head "$branch" --title "release: $tag" --body "Merging this releases $tag. Once CI passes on main, the version is tagged and built, then waits for approval in the Release environment before anything is published.

To change the notes, edit the changelog on this branch. To leave it for later, close this pull request."
fi
