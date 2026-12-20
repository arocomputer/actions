"""Keeps the skills copied into a repository's .agents/skills/ the same as their source.

    skills.py check    fails, naming each file, when a copy differs from its source
                       at the pinned commit
    skills.py update   copies in what changed at each source's newest commit and
                       moves the pin; prints the skills it updated

.agents/skills.json lists the sources:

    [{"from": "arocomputer/plugins", "at": "<commit>",
      "skills": {"writings": "writings/skills/writings"}}]

Each key is a path under .agents/skills/ and each value the path it comes from in
the source repository. A folder is copied whole and may hold nothing else; a
single file is copied alone. Run it from the repository's root with GH_TOKEN set.
"""
import filecmp
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

COPIES = Path('.agents/skills')


def fetch(source, commit, into):
    """Unpack a repository at a commit into a folder, and return the folder."""
    archive = Path(into, 'source.tar.gz')
    with open(archive, 'wb') as out:
        subprocess.run(['gh', 'api', f'repos/{source}/tarball/{commit}'], check=True, stdout=out)
    with tarfile.open(archive) as tar:
        top = tar.getnames()[0].split('/')[0]
        tar.extractall(into, filter='data')
    return Path(into, top)


def head(source):
    """The newest commit on a repository's default branch."""
    out = subprocess.run(['gh', 'api', f'repos/{source}/commits/HEAD', '-q', '.sha'],
                         check=True, capture_output=True, text=True)
    return out.stdout.strip()


def files(folder):
    return sorted(p.relative_to(folder) for p in folder.rglob('*') if p.is_file())


def differences(copy, original):
    """The files that differ between a copy and its original, either of which may be a file or a folder."""
    if not original.exists():
        return [f'{copy}: its source no longer has {original.name}']
    if original.is_file():
        same = copy.is_file() and filecmp.cmp(copy, original, shallow=False)
        return [] if same else [str(copy)]
    if not copy.is_dir():
        return [str(copy)]
    names = sorted(set(files(copy)) | set(files(original)))
    return [str(copy / n) for n in names
            if not ((copy / n).is_file() and (original / n).is_file()
                    and filecmp.cmp(copy / n, original / n, shallow=False))]


def replace(copy, original):
    if copy.is_dir():
        shutil.rmtree(copy)
    copy.parent.mkdir(parents=True, exist_ok=True)
    if original.is_dir():
        shutil.copytree(original, copy)
    else:
        shutil.copyfile(original, copy)


def check(entries, root, fetch=fetch):
    """Every copied file that differs from its source at the pinned commit."""
    problems = []
    for entry in entries:
        with tempfile.TemporaryDirectory() as temp:
            source = fetch(entry['from'], entry['at'], temp)
            for name, path in entry['skills'].items():
                problems += differences(root / COPIES / name, source / path)
    return problems


def update(entries, root, fetch=fetch, head=head):
    """Bring each source's copies up to its newest commit. Returns the names updated; a pin moves only when a copy changed."""
    updated = []
    for entry in entries:
        newest = head(entry['from'])
        if newest == entry['at']:
            continue
        with tempfile.TemporaryDirectory() as temp:
            source = fetch(entry['from'], newest, temp)
            stale = [(n, p) for n, p in entry['skills'].items() if differences(root / COPIES / n, source / p)]
            for name, path in stale:
                replace(root / COPIES / name, source / path)
            if stale:
                entry['at'] = newest
                updated += [name.split('/')[0] for name, _ in stale]
    return sorted(set(updated))


if __name__ == '__main__':
    command = sys.argv[1] if len(sys.argv) > 1 else ''
    if command not in ('check', 'update'):
        sys.exit(__doc__)
    config = Path(os.environ.get('CONFIG', '.agents/skills.json'))
    entries = json.loads(config.read_text())
    if command == 'check':
        problems = check(entries, Path('.'))
        if problems:
            sys.exit('These differ from their source. Change a skill in its source repository, '
                     'then run the skills action with mode update:\n' + '\n'.join(problems))
    else:
        names = update(entries, Path('.'))
        if names:
            config.write_text(json.dumps(entries, indent=2) + '\n')
        print(', '.join(names))
