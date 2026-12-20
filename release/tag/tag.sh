#!/bin/sh
# Tags a release once its pull request has merged: the checked-out commit of main
# gets its changelog's newest version as a tag, if it has none yet. With nothing
# to release it says so and succeeds, so it can run after every push to main. The
# commit must be on main, have passed CI and have notes for the version. Each
# ALSO names another tag for the same commit, with {tag} standing for the
# version: go/{tag} for a Go module in a subfolder. TAG_NAME names the release's
# own tag the same way, the bare version unless set: ts/{tag} when no tag
# should be a bare version. In a changelog several clients share, a section is
# headed by its whole tag ("## go/v1.2.0") and TAG_NAME go/{tag} releases only
# those; a changelog with no heading under a folder is read by its bare versions.
# Run it in a full clone (fetch-depth 0) with git's identity configured and an
# origin it can push tags to; CI is checked with gh unless empty.
# DEFAULT_BRANCH names the branch releases come from, main unless set.
# usage: tag.sh CHANGELOG CI [ALSO...]
set -eu
. "$(dirname "$0")/../version.sh"
main=${DEFAULT_BRANCH:-main}
fail() { echo "$*" >&2; exit 1; }
[ "$#" -ge 2 ] || fail 'usage: tag.sh CHANGELOG CI [ALSO...]'
changelog=$1 ci=$2
shift 2
own=${TAG_NAME:-}
[ -n "$own" ] || own='{tag}'
folder=${own%%\{tag\}*}
section=$(awk -v folder="$folder" '
  /^## / && $2 ~ /\// { shared = 1 }
  /^## / && folder != "" && !own && index($2, folder "v") == 1 { own = $2 }
  /^## v[0-9]/ && !bare { bare = $2 }
  END { if (own) print own; else if (bare && (folder == "" || !shared)) print bare }
' "$changelog")
[ -n "$section" ] || { echo 'No release yet; nothing to tag.'; exit 0; }
tag=${section##*/}
own=$(printf '%s\n' "$own" | sed "s|{tag}|$tag|")
# The bare version counts too: a release from before TAG_NAME was set isn't released again.
for released in "$own" "$tag"; do
  [ -z "$(git ls-remote --tags origin "refs/tags/$released")" ] || { echo "$released is already released; nothing to tag."; exit 0; }
done
commit=$(git rev-parse HEAD)
git merge-base --is-ancestor "$commit" "origin/$main" || fail "$commit isn't on $main."
"$(dirname "$0")/../notes/notes.sh" "$section" "$changelog" > /dev/null
if [ -n "$ci" ]; then
  result=$(gh run list --workflow "$ci" --branch "$main" --event push --commit "$commit" --json status,conclusion \
    -q '.[0] | "\(.status) \(.conclusion)"')
  [ "$result" = 'completed success' ] || fail "$ci on $main for $commit is '${result:-not run}'; it must pass first."
fi
refs=
for name in "$own" "$@"; do
  name=$(printf '%s\n' "$name" | sed "s|{tag}|$tag|")
  printf '%s\n' "$name" | grep -Eq "^([a-z0-9._-]+/)*$release_version\$" ||
    fail "$name isn't a release tag (vX.Y.Z, or vX.Y.Z-suffix for a pre-release, optionally under a folder)."
  git tag -a "$name" -m "$name" "$commit"
  refs="$refs refs/tags/$name"
done
# All of them or none, so a failed push can simply be run again.
# shellcheck disable=SC2086 # refs is a word list on purpose
git push -q --atomic origin $refs
echo "Tagged $commit as$(echo "$refs" | sed 's| refs/tags/| |g')."
