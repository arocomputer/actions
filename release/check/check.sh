#!/bin/sh
# Checks that a release tag is one main can stand behind. MODE is how the repository
# releases: "on-main" when the tagged commit is on main, or "release-commit" when the
# tag points at one commit on top of main that only adds its notes to the changelog.
# The tag may sit under folders (ts/v1.2.0); its version is what follows them.
# Either way the changelog needs a nonempty section for the tag, or for its version
# in a changelog that names no folder, and, unless CI is
# empty, the CI workflow must have passed on main for the commit the release builds on.
# Run it in a full clone (fetch-depth 0) with GH_TOKEN set.
# DEFAULT_BRANCH names the branch releases come from, main unless set.
# usage: check.sh TAG MODE CHANGELOG CI
set -eu
. "$(dirname "$0")/../version.sh"
main=${DEFAULT_BRANCH:-main}
tag=$1 mode=$2 changelog=$3 ci=$4
version=${tag##*/}
{ is_release "$version" && printf '%s\n' "${tag%"$version"}" | grep -Eq '^([a-z0-9._-]+/)*$'; } ||
  { echo "$tag isn't a release tag (vX.Y.Z, or vX.Y.Z-suffix for a pre-release, optionally under a folder)." >&2; exit 1; }
commit=$(git rev-parse "refs/tags/$tag^{commit}")
# A full checkout already has main; fetching would need credentials a private repository's checkout dropped.
git rev-parse -q --verify "refs/remotes/origin/$main" > /dev/null || git fetch -q origin "$main"
case $mode in
  on-main)
    git merge-base --is-ancestor "$commit" "origin/$main" || { echo "$tag isn't on $main." >&2; exit 1; }
    base=$commit ;;
  release-commit)
    base=$(git rev-parse "$commit^")
    git merge-base --is-ancestor "$base" "origin/$main" || { echo "$tag isn't a release commit on top of $main." >&2; exit 1; }
    changed=$(git diff --name-only "$base" "$commit")
    [ "$changed" = "$changelog" ] || { echo "The $tag release commit may only change $changelog." >&2; exit 1; } ;;
  *) echo "Unknown mode $mode: use on-main or release-commit." >&2; exit 1 ;;
esac
git show "$commit:$changelog" > "${TMPDIR:-/tmp}/changelog.md"
"$(dirname "$0")/../notes/notes.sh" "$tag" "${TMPDIR:-/tmp}/changelog.md" > /dev/null
if [ -n "$ci" ]; then
  result=$(gh run list --workflow "$ci" --branch "$main" --event push --commit "$base" --json status,conclusion \
    -q '.[0] | "\(.status) \(.conclusion)"')
  [ "$result" = 'completed success' ] || { echo "$ci on $main for $base is '${result:-not run}'; it must pass first." >&2; exit 1; }
fi
echo "$tag can be released."
