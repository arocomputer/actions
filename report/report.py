"""Keep one issue open per workflow that is failing on the default branch, or on a release tag.

The report action runs this from a workflow_run trigger, whose `workflows` list
names what to watch. A failed run on the default branch, from a push, schedule,
dispatch, manual run or another workflow, opens an issue (or reopens and updates
its own) naming the jobs and steps that failed; the next successful run closes it
with a comment linking that run. A failed run on a version tag (vX.Y.Z, or
ts/vX.Y.Z under a folder) gets an issue of its own, one per folder, which only
a successful run on that tag or a newer one closes: main passing says nothing
about a broken release. Pull request runs, forks,
cancellations and runs that a newer run or attempt has replaced change nothing.
"""
import json
import os
import re
import sys
from pathlib import Path
from urllib.parse import quote
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'lib'))
from github import pages, request

# The events that run a workflow on the default branch; a dispatch from another
# repository (such as a product asking for a docs sync) counts too.
EVENTS = {'push', 'schedule', 'workflow_dispatch', 'repository_dispatch', 'workflow_run'}


def release_of(run):
    """The folder a pushed version tag sits under ('' for v1.2.0, 'ts/' for ts/v1.2.0), or None
    for any other run. GitHub gives a tag's name as the branch."""
    tag = re.match(r'((?:[a-z0-9._-]+/)*)v\d+\.\d+\.\d+', run['head_branch'] or '') if run['event'] == 'push' else None
    return tag and tag[1]


def failures(repository, run):
    """A line for each job that failed in a run, with the step it stopped at and a link to its log."""
    attempt = run.get('run_attempt', 1)
    jobs = [job for page in pages(f'repos/{repository}/actions/runs/{run["id"]}/attempts/{attempt}/jobs?per_page=100')
            for job in page['jobs'] if job['conclusion'] in {'failure', 'timed_out'}]
    lines = []
    for job in jobs:
        step = next((step['name'] for step in job.get('steps') or [] if step['conclusion'] in {'failure', 'timed_out'}), None)
        lines.append(f'- **{job["name"]}**' + (f' failed at **{step}**' if step else ' failed')
                     + f' · [see the log]({job["html_url"]})')
    return lines or [f'- [See the run]({run["html_url"]})']


def commit(repository, run):
    """A run's commit as a link and its title, the title in code so it can't mention anyone."""
    title = ((run.get('head_commit') or {}).get('message') or '').split('\n', 1)[0].replace('`', "'")
    link = f'[{run["head_sha"][:7]}](https://github.com/{repository}/commit/{run["head_sha"]})'
    return f'{link} `{title}`' if title else link


def report(repository, event):
    run = event['workflow_run']
    branch = event['repository']['default_branch']
    folder = release_of(run)
    release = folder is not None
    if (run['event'] not in EVENTS
            or not (release or run['head_branch'] == branch)
            or (run.get('head_repository') or {}).get('full_name') != repository
            or run['conclusion'] not in {'success', 'failure', 'timed_out'}):
        return
    # A replaced main revision cannot raise an incident. It can clear one: a workflow
    # that merges into main, as a docs sync does, always finishes behind it.
    if (not release and run['conclusion'] != 'success'
            and request(f'repos/{repository}/commits/{quote(branch, safe="")}')['sha'] != run['head_sha']):
        return
    scope = 'event=push' if release else 'branch=' + quote(branch, safe='')
    latest = request(f'repos/{repository}/actions/workflows/{run["workflow_id"]}/runs?{scope}&per_page=30')['workflow_runs']
    latest = [item for item in latest if item['event'] in EVENTS and release_of(item) == folder]
    if (not latest or latest[0]['id'] != run['id']
            or latest[0].get('run_attempt', 1) != run.get('run_attempt', 1)):
        return
    marker = f'<!-- infrastructure-workflow:{run["workflow_id"]}{":release" + (":" + folder if folder else "") if release else ""} -->'
    issues = [issue for page in pages(f'repos/{repository}/issues?state=all&creator=github-actions%5Bbot%5D&per_page=100')
              for issue in page if not issue.get('pull_request') and issue['user']['login'] == 'github-actions[bot]'
              and marker in (issue.get('body') or '')]
    issue = max(issues, key=lambda item: item['number'], default=None)
    if run['conclusion'] == 'success':
        if issue and issue['state'] == 'open':
            path = f'repos/{repository}/issues/{issue["number"]}'
            request(f'{path}/comments', 'POST', {'body': f'Fixed: [run {run["run_number"]}]({run["html_url"]}) passed on {commit(repository, run)}.'})
            request(path, 'PATCH', {'state': 'closed', 'state_reason': 'completed'})
        return
    title = f'Release {run["head_branch"]} failed' if release else f'{run["name"]} is failing on {branch}'
    body = '\n'.join([marker, *failures(repository, run), '',
                      f'[Run {run["run_number"]}]({run["html_url"]}) on {commit(repository, run)}.', ''])
    payload = {'title': title, 'body': body, 'state': 'open'}
    if issue:
        if issue.get('body') != body or issue['state'] != 'open':
            request(f'repos/{repository}/issues/{issue["number"]}', 'PATCH', payload)
    else:
        request(f'repos/{repository}/issues', 'POST', {'title': title, 'body': body})


if __name__ == '__main__':
    report(os.environ['GITHUB_REPOSITORY'], json.loads(Path(os.environ['GITHUB_EVENT_PATH']).read_text()))
