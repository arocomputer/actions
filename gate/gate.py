"""Judges a workflow's jobs for its one required check.

    gate.py    fails, naming each job, unless every job did what was expected

NEEDS is the gate job's needs context as JSON. A job is expected to succeed.
JOBS names the jobs that a plan may skip, one a line as "JOB: PART": such a job
must succeed when the plan calls for PART and be skipped when it doesn't.
"JOB: !PART" is the reverse, for a job that stands in when PART is skipped.

The plan is the "plan" output of the job named changes, as the changes action
writes it. A job that fails, is cancelled, or is skipped against the plan fails
the gate, and so does a skipped job when there is no plan to say so. A PART the
plan doesn't have is refused, so a misspelled name can't pass as a planned skip.
"""
import json
import os
import sys


def expected(needs, jobs):
    """What each job's result should be, as {job: 'success' | 'skipped'}."""
    plan = json.loads(needs.get('changes', {}).get('outputs', {}).get('plan') or '{}')
    want = {job: 'success' for job in needs}
    for line in jobs.splitlines():
        if not line.strip():
            continue
        job, _, part = (word.strip() for word in line.partition(':'))
        if job not in needs or not part:
            raise ValueError(f'Not "JOB: PART" for a job this one needs: {line.strip()}')
        if not plan:
            continue
        name = part.lstrip('!')
        if name not in plan:
            raise ValueError(f'{job} names the part {name}, which the plan does not have: {", ".join(plan)}')
        want[job] = 'success' if (plan[name] is True) != part.startswith('!') else 'skipped'
    return want


def problems(needs, jobs=''):
    """One line for each job whose result isn't the expected one."""
    return [f'{job} was expected to end as {want}, not {needs[job]["result"]}.'
            for job, want in expected(needs, jobs).items() if needs[job]['result'] != want]


def main():
    found = problems(json.loads(os.environ['NEEDS']), os.environ.get('JOBS', ''))
    for line in found:
        print(f'::error::{line}')
    sys.exit(1 if found else 0)


if __name__ == '__main__':
    main()
