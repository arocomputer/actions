#!/bin/sh
# Tags the main commit a release was requested for, after checking it can stand
# behind one: the run is on main, the commit is main's head and passed CI, the
# changelog has notes for the tag, and none of the tags exist yet. The first tag
# is the release (vX.Y.Z); any others, such as go/vX.Y.Z for a Go module in a
# subfolder, go on the same commit. With DRY_RUN=true it checks and tags nothing.
# Run it in a checkout of main with GITHUB_REF and GITHUB_SHA set, git's identity
# configured and a remote it can push tags to; CI is checked with gh unless empty.
# usage: tag.sh COMMIT CHANGELOG CI TAG [TAG...]
set -eu
fail() { echo "$*" >&2; exit 1; }
[ "$#" -ge 4 ] || fail 'usage: tag.sh COMMIT CHANGELOG CI TAG [TAG...]'
commit=$1 changelog=$2 ci=$3
shift 3
tag=$1
[ "${GITHUB_REF:-}" = refs/heads/main ] || fail 'Run releases from main.'
printf '%s\n' "$commit" | grep -Eq '^[0-9a-f]{40}$' || fail "$commit isn't a full commit SHA."
for name in "$@"; do
  printf '%s\n' "$name" | grep -Eq '^([a-z0-9._-]+/)*v(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)(-[0-9A-Za-z.]+)?$' ||
    fail "$name isn't a release tag (vX.Y.Z, or vX.Y.Z-suffix for a pre-release, optionally under a folder)."
  [ -z "$(git ls-remote --tags origin "refs/tags/$name")" ] || fail "$name already exists."
done
case $tag in v*) ;; *) fail "The first tag, $tag, must be the release's own vX.Y.Z." ;; esac
[ "$commit" = "${GITHUB_SHA:-}" ] && [ "$commit" = "$(git rev-parse HEAD)" ] ||
  fail 'Main moved after the release was requested; check CI and request it again.'
"$(dirname "$0")/../notes/notes.sh" "$tag" "$changelog" > /dev/null
if [ -n "$ci" ]; then
  result=$(gh run list --workflow "$ci" --branch main --event push --commit "$commit" --json status,conclusion \
    -q '.[0] | "\(.status) \(.conclusion)"')
  [ "$result" = 'completed success' ] || fail "$ci on main for $commit is '${result:-not run}'; it must pass first."
fi
if [ "${DRY_RUN:-false}" = true ]; then
  echo "Dry run: $* would tag $commit; nothing was tagged."
  exit 0
fi
refs=
for name in "$@"; do
  git tag -a "$name" -m "$name" "$commit"
  refs="$refs refs/tags/$name"
done
# shellcheck disable=SC2086 # refs is a word list on purpose
git push -q origin $refs
echo "Tagged $commit as $*."
