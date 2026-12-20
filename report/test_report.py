"""Report current main failures quietly without following PR or stale metadata."""
import copy
import unittest
from unittest.mock import patch
from report import report

REPO = 'owner/site'
RUN = {'name': 'Deploy', 'event': 'push', 'head_branch': 'main', 'head_repository': {'full_name': REPO},
       'conclusion': 'failure', 'head_sha': 'a'*40, 'id': 7, 'workflow_id': 10, 'run_attempt': 1,
       'run_number': 4, 'html_url': 'https://github.com/owner/site/actions/runs/7',
       'head_commit': {'message': 'fix: ask @types/node\n\nMore.'}}


JOBS = [{'jobs': [{'name': 'build', 'conclusion': 'success', 'html_url': 'https://x/1'},
                  {'name': 'tests (linux)', 'conclusion': 'failure', 'html_url': 'https://x/2',
                   'steps': [{'name': 'Set up', 'conclusion': 'success'}, {'name': 'Run tests', 'conclusion': 'failure'}]}]}]


def event(run=RUN):
    return {'repository': {'default_branch': 'main'}, 'workflow_run': copy.deepcopy(run)}


def issue(state='open'):
    return {'number': 2, 'state': state, 'user': {'login': 'github-actions[bot]'}, 'body': '<!-- infrastructure-workflow:10 -->'}


class ReporterTests(unittest.TestCase):
    def test_ignores_pr_fork_cancelled_and_other_branch_runs(self):
        for change in ({'event': 'pull_request'}, {'head_repository': {'full_name': 'fork/site'}}, {'conclusion': 'cancelled'}, {'head_branch': 'topic'}):
            data = event(); data['workflow_run'].update(change)
            with patch('report.request') as api:
                report(REPO, data)
            api.assert_not_called()

    def test_stale_source_or_attempt_cannot_write(self):
        for responses in ([{'sha': 'b'*40}], [{'sha': 'a'*40}, {'workflow_runs': [RUN | {'run_attempt': 2}]}]):
            with patch('report.request', side_effect=responses) as api, patch('report.pages') as pages:
                report(REPO, event())
            pages.assert_not_called()
            self.assertTrue(all(len(call.args) == 1 for call in api.call_args_list))

    def test_failure_creates_one_unlabelled_issue(self):
        with patch('report.request', side_effect=[{'sha': 'a'*40}, {'workflow_runs': [RUN]}, {}]) as api, patch('report.pages', side_effect=[[[]], JOBS]):
            report(REPO, event())
        self.assertEqual(api.call_args.args[1], 'POST')
        self.assertNotIn('labels', api.call_args.args[2])

    def test_failure_names_the_failed_job_step_and_commit(self):
        with patch('report.request', side_effect=[{'sha': 'a'*40}, {'workflow_runs': [RUN]}, {}]) as api, patch('report.pages', side_effect=[[[]], JOBS]):
            report(REPO, event())
        payload = api.call_args.args[2]
        self.assertEqual(payload['title'], 'Deploy is failing on main')
        self.assertIn('- **tests (linux)** failed at **Run tests** · [see the log](https://x/2)', payload['body'])
        self.assertNotIn('**build**', payload['body'])
        self.assertIn('`fix: ask @types/node`', payload['body'])

    def test_failure_reopens_existing_issue(self):
        with patch('report.request', side_effect=[{'sha': 'a'*40}, {'workflow_runs': [RUN]}, {}]) as api, patch('report.pages', side_effect=[[[issue('closed')]], JOBS]):
            report(REPO, event())
        self.assertEqual(api.call_args.args[:2], (f'repos/{REPO}/issues/2', 'PATCH'))
        self.assertEqual(api.call_args.args[2]['state'], 'open')

    def test_success_says_which_run_fixed_it_and_closes_the_issue(self):
        run = RUN | {'conclusion': 'success'}
        with patch('report.request', side_effect=[{'workflow_runs': [run]}, {}, {}]) as api, patch('report.pages', return_value=[[issue()]]):
            report(REPO, event(run))
        comment, close = (call.args for call in api.call_args_list[-2:])
        self.assertEqual(comment[:2], (f'repos/{REPO}/issues/2/comments', 'POST'))
        self.assertIn(RUN['html_url'], comment[2]['body'])
        self.assertEqual((close[0], close[2]['state']), (f'repos/{REPO}/issues/2', 'closed'))

    def test_healthy_run_without_incident_stays_quiet(self):
        run = RUN | {'conclusion': 'success'}
        with patch('report.request', side_effect=[{'workflow_runs': [run]}]) as api, patch('report.pages', return_value=[[]]):
            report(REPO, event(run))
        self.assertEqual(api.call_count, 1)

    def test_failed_release_gets_its_own_issue_though_main_moved_on(self):
        run = RUN | {'name': 'release', 'head_branch': 'v1.2.0'}
        main = RUN | {'id': 8, 'event': 'workflow_run', 'conclusion': 'success'}
        with patch('report.request', side_effect=[{'workflow_runs': [main, run]}, {}]) as api, patch('report.pages', side_effect=[[[issue()]], JOBS]):
            report(REPO, event(run))
        path, method, payload = api.call_args.args
        self.assertEqual((path, method), (f'repos/{REPO}/issues', 'POST'))
        self.assertEqual(payload['title'], 'Release v1.2.0 failed')

    def test_passing_main_leaves_a_failed_release_open(self):
        run = RUN | {'name': 'release', 'event': 'workflow_run', 'conclusion': 'success'}
        failed = issue() | {'body': '<!-- infrastructure-workflow:10:release -->'}
        with patch('report.request', side_effect=[{'workflow_runs': [run]}]) as api, patch('report.pages', return_value=[[failed]]):
            report(REPO, event(run))
        self.assertEqual(api.call_count, 1)

    def test_next_good_release_closes_the_failed_ones_issue(self):
        run = RUN | {'name': 'release', 'head_branch': 'v1.2.1', 'conclusion': 'success'}
        failed = issue() | {'body': '<!-- infrastructure-workflow:10:release -->'}
        with patch('report.request', side_effect=[{'workflow_runs': [run]}, {}, {}]) as api, patch('report.pages', return_value=[[failed]]):
            report(REPO, event(run))
        self.assertEqual(api.call_args.args[2]['state'], 'closed')

    def test_a_release_under_a_folder_has_its_clients_own_issue(self):
        run = RUN | {'name': 'release', 'head_branch': 'ts/v1.2.0'}
        other = RUN | {'id': 8, 'head_branch': 'go/v1.2.0', 'conclusion': 'success'}
        theirs = issue() | {'body': '<!-- infrastructure-workflow:10:release:go -->'}
        with patch('report.request', side_effect=[{'workflow_runs': [other, run]}, {}]) as api, patch('report.pages', side_effect=[[[theirs]], JOBS]):
            report(REPO, event(run))
        path, method, payload = api.call_args.args
        self.assertEqual((path, method, payload['title']), (f'repos/{REPO}/issues', 'POST', 'Release ts/v1.2.0 failed'))
        self.assertIn('<!-- infrastructure-workflow:10:release:ts/ -->', payload['body'])

    def test_a_passing_run_that_moved_main_itself_still_closes_the_issue(self):
        run = RUN | {'name': 'Sync docs', 'event': 'repository_dispatch', 'conclusion': 'success'}
        with patch('report.request', side_effect=[{'workflow_runs': [run]}, {}, {}]) as api, patch('report.pages', return_value=[[issue()]]):
            report(REPO, event(run))
        self.assertEqual(api.call_args.args[2]['state'], 'closed')
        self.assertFalse(any('/commits/' in call.args[0] for call in api.call_args_list))

    def test_docs_sync_started_by_a_product_reports_too(self):
        run = RUN | {'name': 'Sync docs', 'event': 'repository_dispatch'}
        with patch('report.request', side_effect=[{'sha': 'a'*40}, {'workflow_runs': [run]}, {}]) as api, patch('report.pages', side_effect=[[[]], JOBS]):
            report(REPO, event(run))
        self.assertEqual(api.call_args.args[1], 'POST')
