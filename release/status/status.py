"""Tell a release's pull request where the release stands, in one comment.

The release workflow runs this on a version tag: with "ready" once everything is
built, so the comment links the run that waits for approval and mentions whoever
merged the pull request, and with "done" at the end, when the comment becomes
where to get the release, or which jobs failed. The pull request is the merged
one release/prepare opened, from the branch release/TAG; without one (a tag
pushed by hand) there is nothing to tell. A tag under folders (ts/v1.2.0) is
spoken of by its version, v1.2.0.
"""
import os
import sys
from pathlib import Path
from urllib.parse import quote
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent / 'lib'))
from github import pages, request

MARKER = '<!-- release-status -->'


def links(text, tag):
    """The "NAME URL" lines of the links input as Markdown, with {tag} (vX.Y.Z) and {version} (X.Y.Z) filled in."""
    pairs = [line.rsplit(maxsplit=1) for line in text.splitlines() if line.strip()]
    return [f'[{name}]({url.replace("{tag}", tag).replace("{version}", tag.removeprefix("v"))})' for name, url in pairs]


def message(state, tag, run, page, merger, jobs, places):
    """The comment for a state: ready, or done with the run's jobs, which say how it went."""
    if state == 'ready':
        return (f'@{merger} **{tag} is built and ready to publish.**\n\n'
                f'### [Review and approve →]({run})\n\nChoose **Review deployments** on that page.')
    failed = [job for job in jobs if job['conclusion'] in {'failure', 'timed_out', 'cancelled'}]
    if failed:
        return '\n'.join([f'**{tag} didn\'t finish releasing.**', '',
                          *(f'- **{job["name"]}** {"was cancelled" if job["conclusion"] == "cancelled" else "failed"}'
                            f' · [see the log]({job["html_url"]})' for job in failed), '',
                          f'To try again, choose **Re-run failed jobs** on [the run]({run}).'])
    return f'**{tag} is released:** ' + ' · '.join([f'[GitHub]({page})', *places])


def main():
    repository, ref, run = (os.environ[name] for name in ('GITHUB_REPOSITORY', 'TAG', 'GITHUB_RUN_ID'))
    tag = ref.rsplit('/', 1)[-1]
    state = os.environ['STATE']
    if state not in {'ready', 'done'}:
        sys.exit(f'Unknown state {state}: use ready or done.')
    owner = repository.split('/')[0]
    # release/prepare names the branch after the whole tag; older ones used the version alone.
    number = next((pull['number'] for branch in dict.fromkeys([ref, tag])
                   for pull in request(f'repos/{repository}/pulls?state=closed&head={quote(f"{owner}:release/{branch}", safe="")}')
                   if pull['merged_at']), None)
    if number is None:
        print(f'No merged pull request released {tag}; nothing to tell.')
        return
    merger = request(f'repos/{repository}/pulls/{number}')['merged_by']['login']
    attempt = os.environ.get('GITHUB_RUN_ATTEMPT', '1')
    jobs = [] if state == 'ready' else [
        job for page in pages(f'repos/{repository}/actions/runs/{run}/attempts/{attempt}/jobs?per_page=100') for job in page['jobs']]
    server = os.environ.get('GITHUB_SERVER_URL', 'https://github.com')
    body = f'{MARKER}\n' + message(state, tag, f'{server}/{repository}/actions/runs/{run}',
                                   f'{server}/{repository}/releases/tag/{quote(ref, safe="")}', merger, jobs,
                                   links(os.environ.get('LINKS', ''), tag)) + '\n'
    comments = f'repos/{repository}/issues/{number}/comments'
    mine = next((comment['id'] for page in pages(f'{comments}?per_page=100') for comment in page
                 if comment['user']['type'] == 'Bot' and comment['body'].startswith(MARKER)), None)
    if mine:
        request(f'repos/{repository}/issues/comments/{mine}', 'PATCH', {'body': body})
    else:
        request(comments, 'POST', {'body': body})
    print(f'Told #{number} that {tag} is {state}.')


if __name__ == '__main__':
    main()
