"""Give a Dependabot pull request a title and description that say what it updates.

Dependabot's title for a grouped update is vague ("Bump the "dependencies" group
with 1 update across multiple ecosystems") and its description ends in
instructions about Dependabot itself. The updates action runs this on a checkout
of the repository's default branch: it reads Dependabot's description and
replaces the title and description with a table of the packages, their versions,
release type, what uses them and links to their changes, keeping the release
notes folded below. A description it already wrote carries MARKER and is left
alone; when Dependabot rewrites its own, the marker is gone and this describes
the new one.
"""
import json
import os
import re
import sys
import tomllib
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'lib'))
from github import request

MARKER = '<!-- described-update -->'
UPDATE = re.compile(r'^Updates (?:the requirements on )?`([^`]+)` (?:from (\S+) )?to (\S+?)\.?$', re.M)
SOURCE = re.compile(r'\[([^\]]+)\]\((https://[^)\s]+)\)')
CHANGES = re.compile(r'href="(https://github\.com/[^"]+)">compare view</a>')
PREFIX = re.compile(r'^([a-z]+(?:\([^)]*\))?!?): ')
# Dependabot's closing text about itself, which the description drops.
FOOTER = re.compile(r'^(?:---\s*)?(?:Dependabot will resolve|<details>\s*<summary>Dependabot commands)', re.M)
# Shown while Dependabot rebases; editing the pull request then could stop it.
REBASING = 'Dependabot is rebasing this PR'
COMMIT = re.compile(r'[0-9a-f]{40}')
SKIP = {'node_modules', '.git', 'vendor', 'target', 'dist'}


def short(version):
    """A version as people read it: a pinned commit cut to seven characters."""
    return version[:7] if version and COMMIT.fullmatch(version) else version


def size(old, new):
    """Whether a version change is a major, minor or patch release, or '' if unclear."""
    if any(v and COMMIT.fullmatch(v) for v in (old, new)):
        return ''
    parse = lambda v: [int(part) for part in re.findall(r'\d+', v or '')[:3]]
    old, new = parse(old), parse(new)
    if len(old) < 3 or len(new) < 3:
        return ''
    for kind, a, b in zip(('major', 'minor', 'patch'), old, new):
        if a != b:
            return kind
    return ''


def uses(root):
    """What each dependency is for, from the manifests and workflows under root.

    Runtime: what the project ships with. Development: tests, builds and
    tooling. CI: an action a workflow uses. A dependency found nowhere is
    Indirect, pulled in by another one.
    """
    found = {}
    files = [p for p in Path(root).rglob('*') if p.is_file() and not SKIP & set(p.parts)]
    for path in files:
        try:
            if path.name == 'package.json':
                package = json.loads(path.read_text())
                for key, role in (('dependencies', 'Runtime'), ('optionalDependencies', 'Runtime'),
                                  ('peerDependencies', 'Runtime'), ('devDependencies', 'Development')):
                    for name in package.get(key) or {}:
                        found.setdefault(name, role)
            elif path.name == 'go.mod':
                for name, rest in re.findall(r'^\s*(?:require\s+)?([\w.\-]+\.[\w.\-/]+)\s+v\S+(.*)$',
                                             path.read_text(), re.M):
                    found.setdefault(name, 'Indirect' if '// indirect' in rest else 'Runtime')
            elif path.name == 'Cargo.toml':
                cargo = tomllib.loads(path.read_text())
                tables = [cargo, *(cargo.get('target') or {}).values(), cargo.get('workspace') or {}]
                for table in tables:
                    for key, role in (('dependencies', 'Runtime'), ('dev-dependencies', 'Development'),
                                      ('build-dependencies', 'Development')):
                        for name in table.get(key) or {}:
                            found.setdefault(name, role)
            elif path.suffix in {'.yml', '.yaml'} and '.github' in path.parts or path.name in {'action.yml', 'action.yaml'}:
                for name in re.findall(r'uses:\s*["\']?([\w.\-]+/[\w.\-]+)[^@\s]*@', path.read_text()):
                    found[name] = 'CI'
        except (ValueError, OSError, tomllib.TOMLDecodeError):
            continue  # A manifest that doesn't parse can't say what anything is for.
    return found


def names(updates):
    """The packages for a title: all of up to three, else the first two and a count."""
    shown = [u['name'] for u in updates]
    if len(shown) > 3:
        return f'{shown[0]}, {shown[1]} and {len(shown) - 2} more'
    return ' and '.join(filter(None, [', '.join(shown[:-1]), shown[-1]]))


def describe(title, body, roles):
    """The new (title, description) for Dependabot's, or None to leave it as it is."""
    if MARKER in body or REBASING in body:
        return None
    footer = FOOTER.search(body)
    text = body[:footer.start()] if footer else body
    sources = dict(SOURCE.findall(text.split('\n', 1)[0]))
    found = list(UPDATE.finditer(text))
    if not found:
        return None
    updates = []
    for i, match in enumerate(found):
        name, old, new = match.groups()
        notes = text[match.end():found[i + 1].start() if i + 1 < len(found) else len(text)].strip()
        changes = CHANGES.search(notes)
        updates.append({'name': name, 'old': short(old), 'new': short(new), 'size': size(old, new),
                        'use': roles.get(name, 'Indirect'), 'source': sources.get(name),
                        'changes': changes and changes.group(1), 'notes': notes})

    prefix = PREFIX.match(title)
    single = updates[0] if len(updates) == 1 else None
    title = (f'{prefix.group(1) if prefix else "chore(deps)"}: update {names(updates)}'
             + (f' to {single["new"]}' if single else ''))
    major = [u for u in updates if u['size'] == 'major']
    if major:
        summary = (f'Includes a major update ({names(major)}), which can change behaviour: '
                   'read its release notes before merging.')
    elif single:
        summary = f'A {single["size"] or "version"} update.'
    else:
        summary = 'Minor and patch releases only.'
    rows = [f'| {"[%s](%s)" % (u["name"], u["source"]) if u["source"] else u["name"]} '
            f'| {u["old"] + " → " if u["old"] else ""}{u["new"]} | {u["size"].capitalize() or "—"} '
            f'| {u["use"]} | {"[Changes](%s)" % u["changes"] if u["changes"] else ""} |' for u in updates]
    lines = [MARKER, summary, '', '| Package | Version | Type | Used by | |',
             '| --- | --- | --- | --- | --- |', *rows]
    notes = [u for u in updates if u['notes']]
    if notes:
        lines += ['', '### Release notes', '']
        for u in notes:
            version = f'{u["old"]} → {u["new"]}' if u['old'] else u['new']
            lines += [f'<details><summary>{u["name"]} {version}</summary>', '',
                      u['notes'], '', '</details>', '']
    return title, '\n'.join(lines).rstrip() + '\n'


def main():
    event = json.loads(Path(os.environ['GITHUB_EVENT_PATH']).read_text())
    repository = event['repository']['full_name']
    number = event['pull_request']['number']
    current = request(f'repos/{repository}/pulls/{number}')
    described = describe(current['title'], current.get('body') or '', uses('.'))
    if described:
        title, body = described
        request(f'repos/{repository}/pulls/{number}', 'PATCH', {'title': title, 'body': body})
        print(f'Described #{number}: {title}')
    else:
        print(f'#{number} is already described, or not a Dependabot update.')


if __name__ == '__main__':
    main()
