import subprocess
import unittest
from unittest.mock import patch
import github


def done(code, out='', err=''):
    return subprocess.CompletedProcess([], code, out, err)


class RequestTest(unittest.TestCase):
    def test_a_server_error_is_tried_once_more(self):
        with patch('subprocess.run', side_effect=[done(1, err='gh: Bad Gateway (HTTP 502)'), done(0, '{"sha": "a"}')]), \
             patch('time.sleep'):
            self.assertEqual(github.request('repos/o/r/commits/main'), {'sha': 'a'})

    def test_any_other_failure_raises_with_ghs_message(self):
        with patch('subprocess.run', return_value=done(1, err='gh: Not Found (HTTP 404)')) as run:
            with self.assertRaisesRegex(github.GitHubError, 'HTTP 404'):
                github.request('repos/o/r/commits/main')
            self.assertEqual(run.call_count, 1)
