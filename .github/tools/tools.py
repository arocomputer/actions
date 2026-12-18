"""Moves the tools in tools.json (actionlint, zizmor, Gitleaks) to their latest releases.

Dependabot can't see a tool that lint or secrets downloads, so the Tools workflow
runs this weekly. A release is taken only once it is a week old, like Dependabot's
cooldown, and only if the archive downloaded from it hashes to the digest GitHub
recorded for the asset. Each move is written to tools.json and noted under
"## Unreleased" in the changelog of the action that downloads the tool (its
"action" in tools.json); the workflow opens the pull request.
"""
import hashlib
import json
import sys
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'lib'))
from github import request

ROOT = Path(__file__).resolve().parents[2]
COOLDOWN = timedelta(days=7)


def candidate(tool, release, now):
    """The (version, url, sha256) to move the tool to, or None to leave it."""
    version = release['tag_name'].removeprefix('v')
    published = datetime.fromisoformat(release['published_at'].replace('Z', '+00:00'))
    if version == tool['version'] or release.get('prerelease') or now - published < COOLDOWN:
        return None
    name = tool['asset'].format(version=version)
    asset = next((a for a in release['assets'] if a['name'] == name), None)
    if not asset or not (asset.get('digest') or '').startswith('sha256:'):
        raise ValueError(f"{tool['repository']} {version} has no {name} with a SHA-256 digest")
    return version, asset['browser_download_url'], asset['digest'].removeprefix('sha256:')


def note(changelog, lines):
    """The changelog with the lines added under '## Unreleased', made above the latest release if missing."""
    bullets = ''.join(f'- {line}\n' for line in lines)
    if '\n## Unreleased\n\n' in changelog:
        return changelog.replace('\n## Unreleased\n\n', '\n## Unreleased\n\n' + bullets, 1)
    head, sep, rest = changelog.partition('\n## ')
    return f'{head}\n## Unreleased\n\n{bullets}' + (f'{sep}{rest}' if sep else '')


def main():
    path = ROOT / 'tools.json'
    tools = json.loads(path.read_text())
    now = datetime.now(timezone.utc)
    moved = {}
    for name, tool in tools.items():
        found = candidate(tool, request(f"repos/{tool['repository']}/releases/latest"), now)
        if not found:
            continue
        version, url, digest = found
        with urllib.request.urlopen(url) as response:
            actual = hashlib.sha256(response.read()).hexdigest()
        if actual != digest:
            raise ValueError(f'{url} hashes to {actual}, not the {digest} GitHub recorded')
        moved.setdefault(tool['action'], []).append(f"Moves {name} from {tool['version']} to {version}.")
        tool.update(version=version, sha256=digest)
    if moved:
        path.write_text(json.dumps(tools, indent=2) + '\n')
        for action, lines in moved.items():
            changelog = ROOT / action / 'CHANGELOG.md'
            changelog.write_text(note(changelog.read_text(), lines))
    print('\n'.join(line for lines in moved.values() for line in lines) or 'Every tool is current.')


if __name__ == '__main__':
    main()
