#!/bin/sh
# Prints a release's notes: the body of the CHANGELOG section whose heading is
# "## TAG", optionally followed by more text such as a date ("## v1.2.0 · 2027-01-04").
# Fails unless exactly one section has the tag and it isn't empty.
# usage: notes.sh TAG CHANGELOG
set -eu
awk -v tag="$1" '
  /^## / { on = ($2 == tag); if (on) count++; next }
  on { lines[++n] = $0; if ($0 ~ /[^[:space:]]/) last = n }
  END {
    if (count != 1 || !last) exit 1
    first = 1; while (lines[first] !~ /[^[:space:]]/) first++
    for (i = first; i <= last; i++) print lines[i]
  }
' "$2" || { echo "$2 needs exactly one nonempty \"## $1\" section." >&2; exit 1; }
