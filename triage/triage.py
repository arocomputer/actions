"""Label pull requests and issues from what they touch and what their forms say.

Reads the repository's .github/labels.json from the default branch through the API,
never from the pull request, so it is safe on pull_request_target:

- A pull request gets the label of each area whose paths it changes ("area: NAME"
  unless the area says otherwise), a label from "paths" ({"security": ["src/auth/**"]}) for each that matches, "ci" for workflow and
  Dependabot changes, "documentation" when it changes only docs, and "breaking" for a
  conventional title with "!" ("feat!: ...").
- An issue gets the areas and platform its form's "Area" and "Platform" fields name.
- When an issue's author comments, "status: needs info" comes off.

labels.json can change or turn off each of these rules, and name the form's fields
(lib/config.py).

It only adds labels that exist (the labels action creates them) and never removes one
a person added, except "status: needs info" as above. Dependabot's pull requests are
left to its own labels.
"""
import base64
import json
import os
import re
import sys
from pathlib import Path
from urllib.parse import quote
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'lib'))
from config import areas, fields, platforms, rules
from github import GitHubError, pages, request

BREAKING = re.compile(r'^\w+(\([^)]*\))?!:')


def pattern(glob):
    """A compiled regex for a path glob: ** spans folders, * stays within one."""
    out, i = '', 0
    while i < len(glob):
        if glob.startswith('**/', i):
            out, i = out + '(?:.*/)?', i + 3
        elif glob.startswith('**', i):
            out, i = out + '.*', i + 2
        elif glob[i] == '*':
            out, i = out + '[^/]*', i + 1
        else:
            out, i = out + re.escape(glob[i]), i + 1
    return re.compile(out + r'\Z')


def matches(path, globs):
    return any(pattern(glob).match(path) for glob in globs)


def for_pull_request(config, title, files):
    """The labels a pull request's title and changed files earn."""
    labels = {label for name, label in areas(config).items()
              if any(matches(f, config['areas'][name].get('paths', [])) for f in files)}
    for label, globs in config.get('paths', {}).items():
        if any(matches(f, globs) for f in files):
            labels.add(label)
    rule = rules(config)
    if 'ci' in rule and any(matches(f, rule['ci']['paths']) for f in files):
        labels.add(rule['ci']['label'])
    docs = rule.get('documentation')
    if docs and files and all(matches(f, docs['paths']) and not matches(f, docs['except']) for f in files):
        labels.add(docs['label'])
    if 'breaking' in rule and BREAKING.match(title):
        labels.add(rule['breaking']['label'])
    return labels


def field(body, name):
    """The answer an issue form gave under "### NAME", as a list (dropdowns may allow several)."""
    match = re.search(rf'^###\s+{re.escape(name)}\s*\n+(.*?)(?=^###\s|\Z)', body or '', re.M | re.S)
    if not match:
        return []
    value = match.group(1).strip()
    if not value or value == '_No response_':
        return []
    return [part.strip() for part in value.split(',') if part.strip()]


def for_issue(config, body):
    """The labels an issue form's area and platform answers name."""
    labels = set()
    for question, known in zip(fields(config), (areas(config), platforms(config))):
        known = {name.lower(): label for name, label in known.items()}
        labels |= {known[answer.lower()] for answer in field(body, question) if answer.lower() in known}
    return labels


def config_of(repository, branch):
    try:
        file = request(f'repos/{repository}/contents/{quote(os.environ.get("CONFIG") or ".github/labels.json")}?ref={quote(branch, safe="")}')
    except GitHubError as error:
        if 'HTTP 404' not in str(error):
            raise
        return {}  # no labels.json: shared labels only
    return json.loads(base64.b64decode(file['content']))


def main():
    repository = os.environ['GITHUB_REPOSITORY']
    event_name = os.environ['GITHUB_EVENT_NAME']
    with open(os.environ['GITHUB_EVENT_PATH']) as file:
        event = json.load(file)
    issues = f'repos/{repository}/issues'
    config = config_of(repository, event['repository']['default_branch'])
    if event_name == 'issue_comment':
        issue = event['issue']
        waiting = rules(config).get('needs info', {}).get('label')
        if (event['comment']['user']['login'] == issue['user']['login']
                and any(label['name'] == waiting for label in issue['labels'])):
            request(f'{issues}/{issue["number"]}/labels/{quote(waiting, safe="")}', 'DELETE')
            print(f'removed {waiting}')
        return
    if event_name in ('pull_request_target', 'pull_request'):
        pull = event['pull_request']
        if pull['user']['login'] == 'dependabot[bot]':
            return
        number = pull['number']
        files = [f['filename'] for page in pages(f'repos/{repository}/pulls/{number}/files?per_page=100') for f in page]
        labels = for_pull_request(config, pull['title'], files)
        current = {label['name'] for label in pull['labels']}
    elif event_name == 'issues':
        issue = event['issue']
        number = issue['number']
        labels = for_issue(config, issue['body'])
        current = {label['name'] for label in issue['labels']}
    else:
        return
    existing = {label['name'] for page in pages(f'repos/{repository}/labels?per_page=100') for label in page}
    new = sorted((labels & existing) - current)
    if new:
        request(f'{issues}/{number}/labels', 'POST', {'labels': new})
    print('added: ' + (', '.join(new) or 'nothing'))


if __name__ == '__main__':
    main()
