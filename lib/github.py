"""The JSON-only GitHub boundary the Python actions share: request() and pages(), through gh, so GH_TOKEN is the only credential.

A call that GitHub answers with a server error (5xx) is tried once more, since
those pass on their own; any other failure raises GitHubError with gh's own
message, so the job log says what GitHub refused.
"""
import json
import subprocess
import time


class GitHubError(RuntimeError):
    """A gh api call that failed, carrying gh's message."""


def _gh(command, body=None):
    for attempt in (1, 2):
        result = subprocess.run(command, input=json.dumps(body) if body is not None else None,
                                text=True, capture_output=True)
        if result.returncode == 0:
            return result.stdout
        transient = 'HTTP 5' in result.stderr
        if attempt == 2 or not transient:
            raise GitHubError(f"{' '.join(command)}: {result.stderr.strip() or 'failed'}")
        time.sleep(3)


def request(path, method='GET', body=None):
    command = ['gh', 'api', '--method', method, path]
    if body is not None:
        command += ['--input', '-']
    out = _gh(command, body)
    return json.loads(out) if out.strip() else None


def pages(path):
    return json.loads(_gh(['gh', 'api', '--paginate', '--slurp', path]))
