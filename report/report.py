"""Keep one issue open per workflow that is failing on the default branch.

The report action runs this from a workflow_run trigger, whose `workflows` list
names what to watch. A failed run on the default branch, from a push, schedule,
dispatch or manual run, opens an issue (or reopens and updates its own); the
next successful run closes it. Pull request runs, forks, cancellations and runs
that a newer run or attempt has replaced change nothing.
"""
import json
import os
import sys
from pathlib import Path
from urllib.parse import quote
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'lib'))
from github import pages, request

# The events that run a workflow on the default branch; a dispatch from another
# repository (such as a product asking for a docs sync) counts too.
EVENTS = {'push', 'schedule', 'workflow_dispatch', 'repository_dispatch'}


def report(repository, event):
    run = event['workflow_run']
    branch = event['repository']['default_branch']
    if (run['event'] not in EVENTS
            or run['head_branch'] != branch
            or (run.get('head_repository') or {}).get('full_name') != repository
            or run['conclusion'] not in {'success', 'failure', 'timed_out'}):
        return
    if request(f'repos/{repository}/commits/{quote(branch, safe="")}')['sha'] != run['head_sha']:
        return  # A replaced main revision cannot raise or clear a current incident.
    latest = request(f'repos/{repository}/actions/workflows/{run["workflow_id"]}/runs?branch={quote(branch, safe="")}&per_page=30')['workflow_runs']
    latest = [item for item in latest if item['event'] in EVENTS]
    if (not latest or latest[0]['id'] != run['id']
            or latest[0].get('run_attempt', 1) != run.get('run_attempt', 1)):
        return
    marker = f'<!-- infrastructure-workflow:{run["workflow_id"]} -->'
    issues = [issue for page in pages(f'repos/{repository}/issues?state=all&creator=github-actions%5Bbot%5D&per_page=100')
              for issue in page if not issue.get('pull_request') and issue['user']['login'] == 'github-actions[bot]'
              and marker in (issue.get('body') or '')]
    issue = max(issues, key=lambda item: item['number'], default=None)
    if run['conclusion'] == 'success':
        if issue and issue['state'] == 'open':
            request(f'repos/{repository}/issues/{issue["number"]}', 'PATCH', {'state': 'closed', 'state_reason': 'completed'})
        return
    body = (f'{marker}\nThe **{run["name"]}** workflow failed on the current default branch.\n\n'
            f'[Inspect run #{run["run_number"]}]({run["html_url"]}). '
            'Repeated failures update this issue; a successful current run closes it.\n')
    payload = {'title': f'{run["name"]} infrastructure workflow is failing', 'body': body, 'state': 'open'}
    if issue:
        if issue.get('body') != body or issue['state'] != 'open':
            request(f'repos/{repository}/issues/{issue["number"]}', 'PATCH', payload)
    else:
        request(f'repos/{repository}/issues', 'POST', {'title': payload['title'], 'body': body})


if __name__ == '__main__':
    report(os.environ['GITHUB_REPOSITORY'], json.loads(Path(os.environ['GITHUB_EVENT_PATH']).read_text()))
