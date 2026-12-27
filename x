#!/bin/sh
# Runs what CI runs, so people and agents check a change the same way.
#   ./x test     every action's tests (test_*.py beside each script)
#   ./x workflows actionlint and zizmor over .github/workflows, as the lint action does
#   ./x secrets  Gitleaks over the whole history, as the secrets action does
#   ./x versions every action changed since its last tag has a changelog line
#   ./x check    all four
#   ./x setup    point Git at the hooks in .githooks, once per clone
# workflows and secrets fetch the tools pinned in tools.json into target/tools (Linux x64).
set -eu
cd "$(dirname "$0")"
tools=target/tools

run_test() {
  # In a hook, git points these at this repository, and the tests' own git
  # commands would change it instead of their temporary ones.
  unset $(git rev-parse --local-env-vars)
  for dir in $(find . -name 'test_*.py' -not -path './.git/*' -not -path './target/*' -exec dirname {} \; | sort -u); do
    echo "== $dir"
    (cd "$dir" && python3 -m unittest discover -q -p 'test_*.py')
  done
}

run_workflows() {
  lib/tool.sh actionlint "$tools"
  lib/tool.sh zizmor "$tools"
  "$tools/actionlint" -pyflakes=
  "$tools/zizmor" --offline --no-progress --min-severity medium .github/workflows
}

run_secrets() {
  lib/tool.sh gitleaks "$tools"
  "$tools/gitleaks" git . --log-opts=--all --redact --exit-code 1 --no-banner
}

run_versions() {
  python3 .github/versions/versions.py check
}

# Hooks are installed per clone, so say when a check runs without them.
hooks_hint() {
  [ -n "${CI-}" ] || [ "$(git config core.hooksPath 2> /dev/null)" = .githooks ] ||
    echo "x: this clone's Git hooks aren't installed; run ./x setup." >&2
}

case ${1:-help} in
  test) run_test ;;
  workflows) run_workflows ;;
  secrets) run_secrets ;;
  versions) run_versions ;;
  check) hooks_hint; run_test; run_workflows; run_secrets; run_versions ;;
  setup) git config core.hooksPath .githooks ;;
  *) sed -n '2,9p' "$0" | sed 's/^# \{0,1\}//'; exit 1 ;;
esac
