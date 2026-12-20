"""The comment that follows a release on its pull request."""
import os
import unittest
from unittest.mock import patch
import status

ENV = {'GITHUB_REPOSITORY': 'owner/tool', 'GITHUB_RUN_ID': '7', 'TAG': 'v1.2.0',
       'LINKS': 'npm https://npm.example/tool/v/{version}\n\nHomebrew https://brew.example/{tag}\n'}
PULLS = [{'number': 3, 'merged_at': None}, {'number': 4, 'merged_at': '2027-01-04T00:00:00Z'}]
MINE = {'id': 9, 'user': {'type': 'Bot'}, 'body': f'{status.MARKER}\nready'}


def job(name, conclusion):
    return {'name': name, 'conclusion': conclusion, 'html_url': f'https://x/{name}'}


class StatusTest(unittest.TestCase):
    def tell(self, state, pulls=PULLS, jobs=(), comments=(), tag='v1.2.0', closed=None):
        """Runs the action; returns the write it made, as (path, method, text), or None."""
        answers = {'actions/runs': [{'jobs': list(jobs)}], 'comments': [list(comments)]}
        writes, self.asked = [], []

        def request(path, method='GET', body=None):
            if method != 'GET':
                writes.append((path, method, body['body']))
                return {}
            self.asked.append(path)
            if 'state=closed' in path:
                return next(closed) if closed else pulls
            return {'merged_by': {'login': 'owner'}}

        with patch.dict(os.environ, ENV | {'STATE': state, 'TAG': tag}), patch('status.request', request), \
                patch('status.pages', lambda path: next(v for k, v in answers.items() if k in path)):
            status.main()
        return writes[0] if writes else None

    def test_ready_mentions_who_merged_it_and_links_the_run_to_approve(self):
        path, method, text = self.tell('ready')
        self.assertEqual((path, method), ('repos/owner/tool/issues/4/comments', 'POST'))
        self.assertIn('@owner', text)
        self.assertIn('[Review and approve →](https://github.com/owner/tool/actions/runs/7)', text)

    def test_done_turns_the_same_comment_into_where_to_get_it(self):
        path, method, text = self.tell('done', jobs=[job('publish', 'success'), job('status', None)], comments=[MINE])
        self.assertEqual((path, method), ('repos/owner/tool/issues/comments/9', 'PATCH'))
        self.assertIn('[GitHub](https://github.com/owner/tool/releases/tag/v1.2.0) · [npm](https://npm.example/tool/v/1.2.0)'
                      ' · [Homebrew](https://brew.example/v1.2.0)', text)

    def test_a_tag_under_a_folder_is_spoken_of_by_its_version(self):
        _, _, text = self.tell('done', jobs=[job('publish', 'success')], tag='ts/v1.2.0')
        self.assertIn('**v1.2.0 is released:** [GitHub](https://github.com/owner/tool/releases/tag/ts%2Fv1.2.0)'
                      ' · [npm](https://npm.example/tool/v/1.2.0)', text)
        self.assertIn('release%2Fts%2Fv1.2.0', self.asked[0])

    def test_a_pull_request_from_a_branch_named_by_the_version_alone_is_still_found(self):
        answers = iter([[], PULLS])
        _, _, text = self.tell('done', pulls=None, jobs=[job('publish', 'success')], tag='ts/v1.2.0', closed=answers)
        self.assertIn('is released', text)
        self.assertIn('release%2Fv1.2.0', self.asked[1])

    def test_done_after_a_failure_links_the_failed_jobs_log(self):
        _, _, text = self.tell('done', jobs=[job('publish', 'failure'), job('install', 'skipped')])
        self.assertIn('- **publish** failed · [see the log](https://x/publish)', text)
        self.assertNotIn('install', text)
        self.assertNotIn('is released', text)

    def test_a_tag_no_pull_request_released_is_left_alone(self):
        self.assertIsNone(self.tell('ready', pulls=PULLS[:1]))


if __name__ == '__main__':
    unittest.main()
