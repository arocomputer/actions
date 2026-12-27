"""Tests for gate.py: which job results pass the required check."""
import json
import unittest

import gate

JOBS = 'go: go\nrust: rust\ndocs: !go'


def needs(plan=None, **results):
    jobs = {job: {'result': result, 'outputs': {}} for job, result in results.items()}
    jobs['changes'] = {'result': results.get('changes', 'success'),
                       'outputs': {} if plan is None else {'plan': json.dumps(plan)}}
    return jobs


class Gate(unittest.TestCase):
    def test_every_job_succeeding_passes_without_a_plan(self):
        self.assertEqual(gate.problems({'unit': {'result': 'success'}, 'lint': {'result': 'success'}}), [])

    def test_a_failed_or_cancelled_job_fails(self):
        for result in ('failure', 'cancelled', 'skipped'):
            self.assertEqual(len(gate.problems({'unit': {'result': result}})), 1, result)

    def test_a_job_the_plan_skipped_passes(self):
        results = needs({'go': True, 'rust': False}, go='success', rust='skipped', docs='skipped', lint='success')
        self.assertEqual(gate.problems(results, JOBS), [])

    def test_a_job_skipped_against_the_plan_fails(self):
        results = needs({'go': True, 'rust': True}, go='success', rust='skipped', docs='skipped')
        self.assertEqual(gate.problems(results, JOBS), ['rust was expected to end as success, not skipped.'])

    def test_a_stand_in_runs_when_its_part_is_skipped(self):
        results = needs({'go': False, 'rust': False}, go='skipped', rust='skipped', docs='skipped')
        self.assertEqual(gate.problems(results, JOBS), ['docs was expected to end as success, not skipped.'])

    def test_a_job_that_ran_though_the_plan_skipped_it_fails(self):
        results = needs({'go': False, 'rust': False}, go='success', rust='skipped', docs='success')
        self.assertEqual(gate.problems(results, JOBS), ['go was expected to end as skipped, not success.'])

    def test_no_plan_expects_every_job(self):
        results = needs(None, changes='failure', go='skipped', rust='skipped', docs='skipped')
        self.assertEqual(len(gate.problems(results, JOBS)), 4)

    def test_a_job_the_gate_does_not_need_is_refused(self):
        with self.assertRaises(ValueError):
            gate.problems(needs({'go': True}, go='success'), 'unit: go')

    def test_a_part_the_plan_does_not_have_is_refused(self):
        with self.assertRaises(ValueError):
            gate.problems(needs({'go': True}, go='skipped'), 'go: golang')


if __name__ == '__main__':
    unittest.main()
