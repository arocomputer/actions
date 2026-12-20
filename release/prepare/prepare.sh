#!/bin/sh
# Opens the pull request that releases a version: it moves the changelog's
# "## Unreleased" notes under "## TAG · DATE", leaves a fresh Unreleased above
# them, and sets MANIFEST's version when one is named (a package.json). A tag
# under folders (go/v1.2.0) releases the notes under "## go/Unreleased" when the
# changelog has that section, so several clients can share one file; the release
# goes below every client's Unreleased, above the releases before it. Merging
# it is the release: release/tag tags the version once CI passes on main.
# Running it again for the same version rebuilds the branch from the current
# main and refreshes the open pull request, whose description holds the notes.
# Run it in a checkout of main with git's identity configured, an origin it can
# push to and GH_TOKEN set.
# DEFAULT_BRANCH names the branch releases come from, main unless set.
# usage: prepare.sh TAG CHANGELOG [MANIFEST]
set -eu
. "$(dirname "$0")/../version.sh"
main=${DEFAULT_BRANCH:-main}
fail() { echo "$*" >&2; exit 1; }
[ "$#" -ge 2 ] || fail 'usage: prepare.sh TAG CHANGELOG [MANIFEST]'
tag=$1 changelog=$2 manifest=${3:-}
[ "${GITHUB_REF:-}" = "refs/heads/$main" ] || fail "Run releases from $main."
version=${tag##*/} folder=${tag%"${tag##*/}"}
{ is_release "$version" && printf '%s\n' "$folder" | grep -Eq '^([a-z0-9._-]+/)*$'; } ||
  fail "$tag isn't a release tag (vX.Y.Z, or vX.Y.Z-suffix for a pre-release, optionally under a folder)."
[ -z "$(git ls-remote --tags origin "refs/tags/$tag")" ] || fail "$tag is already released."
awk -v tag="$tag" '/^## / && $2 == tag { found = 1 } END { exit found }' "$changelog" ||
  fail "$changelog already has a $tag section; its pull request has merged."
unreleased=${folder}Unreleased
awk -v name="$unreleased" '/^## / && $2 == name { found = 1 } END { exit !found }' "$changelog" || unreleased=Unreleased
notes=$("$(dirname "$0")/../notes/notes.sh" "$unreleased" "$changelog")

branch="release/$tag"
git checkout -q -B "$branch"
awk -v heading="## $tag · $(date -u +%Y-%m-%d)" -v unreleased="$unreleased" '
  function place() { if (last != "") print ""; print heading; printf "%s", notes; placed = 1 }
  /^## / {
    if (!placed && $2 !~ /^(.*\/)?Unreleased$/) place()
    taking = ($2 == unreleased)
    if (taking) { print; print ""; last = ""; next }
  }
  taking { notes = notes $0 "\n"; next }
  { print; last = $0 }
  END { if (!placed) place() }
' "$changelog" > "$changelog.new"
mv "$changelog.new" "$changelog"
git add -- "$changelog"
if [ -n "$manifest" ]; then
  # Only the version changes; npm pkg set would reformat the whole file.
  awk -v version="${version#v}" '
    !done && sub(/"version": *"[^"]*"/, "\"version\": \"" version "\"") { done = 1 }
    { print }
    END { exit !done }
  ' "$manifest" > "$manifest.new" || fail "$manifest has no version to set."
  mv "$manifest.new" "$manifest"
  git add -- "$manifest"
fi
git commit -qm "release: $tag"
git push -q --force origin "HEAD:refs/heads/$branch"
body="**Merge this to release $tag.** Once it's built, a comment here links you to the approval. Nothing is published before you approve it.

$notes

---

<sub>To change these notes, edit $changelog on this branch. Not ready? Close this pull request.</sub>"
open=$(gh pr list --head "$branch" --state open --json number -q '.[].number')
if [ -z "$open" ]; then
  gh pr create --base "$main" --head "$branch" --title "release: $tag" --body "$body"
else
  gh api -X PATCH "repos/{owner}/{repo}/pulls/$open" -f body="$body" --silent
fi
