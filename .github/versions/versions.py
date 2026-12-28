"""Each action's version: the newest "## vX.Y.Z" in its CHANGELOG.md, released as
the tag <path>/vX.Y.Z (lint/v1.2.0, release/notes/v1.0.0).

    versions.py pending   prints "<path> <version>" for each version not tagged yet;
                          the Release workflow releases those
    versions.py check     fails when an action, or shared code it runs, changed
                          since its latest tag with nothing under "## Unreleased"
                          or a new version in its changelog

Run it from the repository's root in a clone with its tags. Changes to Markdown
and tests never need a release, and neither does a move in tools.json of a tool
another action downloads.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

# Shared files each action runs besides its own folder. Add to it when an action
# starts using something outside its folder.
USES = {
    'plan': ['lib/github.py'],
    'labels': ['lib/config.py', 'lib/github.py'],
    'lint': ['lib/tool.sh', 'tools.json'],
    'report': ['lib/github.py'],
    'secrets': ['lib/tool.sh', 'tools.json'],
    'triage': ['lib/config.py', 'lib/github.py'],
    'updates': ['lib/github.py'],
    'release/check': ['release/notes/notes.sh', 'release/version.sh'],
    'release/prepare': ['release/notes/notes.sh', 'release/version.sh'],
    'release/status': ['lib/github.py'],
    'release/tag': ['release/notes/notes.sh', 'release/version.sh'],
}
VERSION = re.compile(r'v\d+\.\d+\.\d+(-[0-9A-Za-z.]+)?')


def git(*args):
    return subprocess.run(['git', *args], check=True, capture_output=True, text=True).stdout.split('\n')[:-1]


def actions():
    """Every action's path, such as 'lint' or 'release/notes'."""
    return sorted(str(p.parent) for p in Path('.').glob('**/action.yml') if not p.parts[0].startswith('.'))


def sections(changelog):
    """The changelog's "## " headings, newest first, each with whether its section has text."""
    found = []
    for part in re.split(r'^## ', changelog, flags=re.M)[1:]:
        heading, _, body = part.partition('\n')
        found.append((heading.split()[0] if heading.split() else '', bool(body.strip())))
    return found


def newest(changelog):
    """The newest released version in the changelog, or None."""
    return next((h for h, _ in sections(changelog) if VERSION.fullmatch(h)), None)


def ready(changelog, tags):
    """Whether the changelog has something to release: a filled-in "## Unreleased", or a version not yet tagged."""
    first = sections(changelog)[:1]
    if not first:
        return False
    heading, filled = first[0]
    return (heading == 'Unreleased' and filled) or (VERSION.fullmatch(heading) and heading not in tags)


def released(path):
    """The versions an action has tags for, newest first."""
    return [t.removeprefix(path + '/') for t in git('tag', '--list', '--sort=-v:refname', f'{path}/v*')]


def tools(path, commit):
    """The tools an action downloads, as tools.json had them at a commit; none if it had no tools.json."""
    shown = subprocess.run(['git', 'show', f'{commit}:tools.json'], capture_output=True, text=True)
    return {n: t for n, t in json.loads(shown.stdout or '{}').items() if t.get('action') == path}


def changed(path, since):
    """The files an action runs that changed since a tag, leaving out Markdown, tests and
    a tools.json in which only other actions' tools moved."""
    files = git('diff', '--name-only', since, 'HEAD', '--', path, *USES.get(path, []))
    if 'tools.json' in files and tools(path, since) == tools(path, 'HEAD'):
        files.remove('tools.json')
    return [f for f in files if not f.endswith('.md') and not Path(f).name.startswith('test_')]


def main(command):
    problems = []
    for path in actions():
        changelog = Path(path, 'CHANGELOG.md')
        if not changelog.is_file():
            problems.append(f'{path} has no CHANGELOG.md.')
            continue
        text, tags = changelog.read_text(), released(path)
        if command == 'pending':
            version = newest(text)
            if version and version not in tags:
                print(path, version)
        elif tags and not ready(text, tags) and (files := changed(path, f'{path}/{tags[0]}')):
            problems.append(f'{path} changed since {path}/{tags[0]} ({", ".join(files)}): '
                            f'say how under "## Unreleased" in {changelog}.')
    if problems:
        sys.exit('\n'.join(problems))


if __name__ == '__main__':
    if sys.argv[1:] not in (['pending'], ['check']):
        sys.exit('usage: versions.py pending|check')
    main(sys.argv[1])
