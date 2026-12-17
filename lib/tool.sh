#!/bin/sh
# Installs one tool from tools.json into DIR: downloads its pinned release
# archive, checks it against the pinned SHA-256, and unpacks it. Linux x64 only,
# like the archives tools.json names. A tool already in DIR is left alone.
# usage: tool.sh NAME DIR
set -eu
name=$1 dir=$2
[ -x "$dir/$name" ] && exit 0
mkdir -p "$dir"
set -- $(python3 -c '
import json, sys
tool = json.load(open(sys.argv[1]))[sys.argv[2]]
asset = tool["asset"].format(version=tool["version"])
print("https://github.com/%s/releases/download/v%s/%s" % (tool["repository"], tool["version"], asset), tool["sha256"])
' "$(dirname "$0")/../tools.json" "$name")
curl --fail --silent --show-error --location "$1" --output "$dir/$name.tar.gz"
echo "$2  $dir/$name.tar.gz" | sha256sum --check --strict --quiet
tar -xzf "$dir/$name.tar.gz" -C "$dir" "$name"
rm "$dir/$name.tar.gz"
