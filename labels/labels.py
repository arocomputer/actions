"""Keep a repository's labels in line with Aro's shared set and its own areas.

The shared set (set.json) is the same everywhere; .github/labels.json adds what's
the repository's own:

    {"areas": {"tui": {"description": "The terminal interface", "paths": ["internal/tui/**"]}},
     "platforms": ["macOS", "Linux"],
     "paths": {"security": ["src/auth/**"]}}

Areas become "area: NAME", or the name itself when it has a prefix of its own
("go: protocols"), each in its own color from the set's area palette in the order
labels.json lists them, or the "color" an area gives; platforms become
"platform: NAME" in the set's color for that platform. paths are for the triage
action. Each run creates what's missing, fixes colors and descriptions, renames old
names in place (so issues keep them), and deletes retired labels, but never one still
on an open issue or pull request. Labels it doesn't know are left alone.
"""
import json
import os
import re
import sys
from pathlib import Path
from urllib.parse import quote
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'lib'))
from github import pages, request

HERE = Path(__file__).parent
NAME = re.compile(r'^([a-z0-9][a-z0-9.+-]*: )?[a-z0-9][a-z0-9 .+-]*$')


def area_label(name):
    """An area's label: "area: NAME", or the name itself when it carries its own prefix."""
    return name if ': ' in name else f'area: {name}'


def wanted(shared, config):
    """Every label the repository should have, as {name: (color, description)}."""
    labels = {name: tuple(value) for name, value in shared['labels'].items()}
    palette = shared['areas']
    for i, (name, area) in enumerate(config.get('areas', {}).items()):
        if not NAME.match(name):
            raise ValueError(f'area names are lowercase words, with an optional "prefix: ": {name!r}')
        if area_label(name) in labels:
            raise ValueError(f'area is already a label in the set: {name!r}')
        color = area.get('color') or palette[i % len(palette)]
        labels[area_label(name)] = (color.lower(), area.get('description', ''))
    for i, name in enumerate(config.get('platforms', [])):
        color = shared['platforms'].get(name) or palette[-1 - i % len(palette)]
        labels[f'platform: {name}'] = (color, f'Happens only on {name}')
    for label in config.get('paths', {}):
        if label not in labels:
            raise ValueError(f'paths names a label that is not in the set: {label!r}')
    return labels


def renames(shared, config):
    """Old name -> new name: the shared renames, and "area:x" -> "area: x" for unprefixed areas."""
    result = dict(shared['renamed'])
    for name in config.get('areas', {}):
        if area_label(name) != name:
            result[f'area:{name}'] = f'area: {name}'
    return result


def plan(existing, want, renamed, retired, in_use):
    """The API calls that bring existing labels ({name: (color, description)}) to want.

    Returns a list of (action, name, body) with action create, update or delete. Names
    compare case-insensitively, as GitHub's do."""
    have = {name.lower(): name for name in existing}
    steps = []
    for old, new in renamed.items():
        if old.lower() in have and new.lower() not in have:
            steps.append(('update', have[old.lower()], {'new_name': new}))
            existing = {**existing, new: existing[have.pop(old.lower())]}
            have[new.lower()] = new
    for name, (color, description) in want.items():
        current = have.get(name.lower())
        if current is None:
            steps.append(('create', name, {'name': name, 'color': color, 'description': description}))
        elif existing[current] != (color, description) or current != name:
            steps.append(('update', current, {'new_name': name, 'color': color, 'description': description}))
    # An old name that couldn't be renamed (its new name already exists) goes like a retired one.
    for name in [*retired, *renamed]:
        current = have.get(name.lower())
        if current and current.lower() not in {w.lower() for w in want} and current.lower() not in in_use:
            steps.append(('delete', current, None))
    return steps


def main():
    repository = os.environ['GITHUB_REPOSITORY']
    path = Path(os.environ.get('CONFIG', '.github/labels.json'))
    config = json.loads(path.read_text()) if path.exists() else {}
    shared = json.loads(Path(os.environ.get('SET') or HERE / 'set.json').read_text())
    dry = os.environ.get('DRY_RUN') == 'true'
    existing = {label['name']: (label['color'].lower(), label['description'] or '')
                for page in pages(f'repos/{repository}/labels?per_page=100') for label in page}
    in_use = {label['name'].lower()
              for page in pages(f'repos/{repository}/issues?state=open&per_page=100')
              for issue in page for label in issue['labels']}
    steps = plan(existing, wanted(shared, config), renames(shared, config), shared['retired'], in_use)
    for action, name, body in steps:
        target = f'repos/{repository}/labels'
        if not dry:
            if action == 'create':
                request(target, 'POST', body)
            else:
                request(f'{target}/{quote(name, safe="")}', 'PATCH' if action == 'update' else 'DELETE', body)
        print(f'{action} {name}' + (f' -> {body["new_name"]}' if body and body.get('new_name', name) != name else ''))
    kept = [name for name in shared['retired'] if name.lower() in in_use and name in existing]
    for name in kept:
        print(f'kept {name}: still on an open issue or pull request', file=sys.stderr)
    print(f'{len(steps)} change(s)' + (' planned; dry run, nothing changed' if dry else ''))


if __name__ == '__main__':
    main()
