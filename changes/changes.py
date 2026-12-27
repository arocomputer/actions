"""Decides which parts of a repository a change calls for checking, so CI can skip the jobs of the rest.

    changes.py    prints the plan as JSON, such as {"go": true, "rust": false},
                  and writes it to GITHUB_OUTPUT as plan

RULES holds one rule a line, "PARTS: PATTERN PATTERN ...":

    all: README.md docs/*.md fixtures/*    # a comment starts at a # after a space
    go: go/* bench/go/*
    code package: src/*
    none: *.md .github/*

A changed path follows the first rule with a pattern that matches it, and calls
for that rule's parts: one or more names, "all" for every part, or "none". In a
pattern, * matches any run of characters, "/" included. A path no rule matches
calls for every part, so a new folder is checked until a rule says otherwise.

The paths come from GitHub: a pull request's files, or what a push changed. Any
other event, a new or force-pushed branch, a change too large to list, or a
failed lookup calls for every part.
Run it in a workflow with GH_TOKEN set.
"""
import json
import os
import re
import sys
from fnmatch import fnmatchcase
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'lib'))
from github import GitHubError, pages, request  # noqa: E402

# GitHub lists at most this many files for a pull request, and 300 for a push.
MOST = {'pull_request': 3000, 'push': 300}


def parse(text):
    """The rules as [(parts, patterns)], in order. Raises ValueError for a line that isn't a rule."""
    rules = []
    for line in text.splitlines():
        line = re.sub(r'(^|\s)#.*', '', line).strip()
        if not line:
            continue
        parts, colon, patterns = line.partition(':')
        if not colon or not parts.split() or not patterns.split():
            raise ValueError(f'Not a rule, "PARTS: PATTERN ...": {line}')
        rules.append((parts.split(), patterns.split()))
    return rules


def plan(rules, paths):
    """Which parts the paths call for, as {part: bool}. paths is None when they aren't known."""
    names = sorted({part for parts, _ in rules for part in parts} - {'all', 'none'})
    if paths is None:
        return dict.fromkeys(names, True)
    wanted = set()
    for path in paths:
        parts = next((parts for parts, patterns in rules if any(fnmatchcase(path, p) for p in patterns)), ['all'])
        wanted.update(names if 'all' in parts else parts)
    return {name: name in wanted for name in names}


def changed(name, event):
    """The paths the event changed, both sides of a rename, or None when they can't be listed."""
    repository = event.get('repository', {}).get('full_name')
    if name == 'pull_request':
        files = [f for page in pages(f'repos/{repository}/pulls/{event["number"]}/files?per_page=100') for f in page]
    elif name == 'push' and set(event.get('before', '0')) != {'0'} and not event.get('forced'):
        files = request(f'repos/{repository}/compare/{event["before"]}...{event["after"]}').get('files')
        if files is None:
            return None
    else:
        return None
    if len(files) >= MOST[name]:
        return None
    return [path for f in files for path in (f['filename'], f.get('previous_filename')) if path]


def main():
    rules = parse(os.environ['RULES'])
    try:
        paths = changed(os.environ['GITHUB_EVENT_NAME'], json.load(open(os.environ['GITHUB_EVENT_PATH'])))
    except GitHubError as error:
        print(f'::warning::Could not list the changed files, so every part is checked: {error}')
        paths = None
    result = json.dumps(plan(rules, paths))
    print(result)
    with open(os.environ['GITHUB_OUTPUT'], 'a') as out:
        out.write(f'plan={result}\n')


if __name__ == '__main__':
    main()
