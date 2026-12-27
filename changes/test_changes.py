"""Tests for changes.py: how rules turn changed paths into a plan."""
import unittest
from unittest import mock

import changes

RULES = changes.parse('''
    all: README.md docs/*.md   # the guides hold samples for every client
    go: go/* bench/go/*
    rust tools: rust/*
    none: *.md .github/*
''')


class Plan(unittest.TestCase):
    def test_a_path_calls_for_the_parts_of_its_rule(self):
        self.assertEqual(changes.plan(RULES, ['go/chat.go', 'bench/go/deep/x_test.go']),
                         {'go': True, 'rust': False, 'tools': False})
        self.assertEqual(changes.plan(RULES, ['rust/src/lib.rs']), {'go': False, 'rust': True, 'tools': True})

    def test_the_first_matching_rule_wins(self):
        self.assertEqual(changes.plan(RULES, ['README.md']), {'go': True, 'rust': True, 'tools': True})
        self.assertEqual(changes.plan(RULES, ['go/README.md']), {'go': True, 'rust': False, 'tools': False})

    def test_none_calls_for_nothing(self):
        self.assertEqual(changes.plan(RULES, ['AGENTS.md', '.github/workflows/triage.yml']),
                         {'go': False, 'rust': False, 'tools': False})

    def test_a_path_no_rule_matches_calls_for_everything(self):
        self.assertEqual(changes.plan(RULES, ['AGENTS.md', 'x']), {'go': True, 'rust': True, 'tools': True})

    def test_unknown_paths_call_for_everything(self):
        self.assertEqual(changes.plan(RULES, None), {'go': True, 'rust': True, 'tools': True})

    def test_a_hash_inside_a_pattern_is_not_a_comment(self):
        self.assertEqual(changes.parse('none: docs/#draft.md # prose'), [(['none'], ['docs/#draft.md'])])

    def test_a_line_that_is_not_a_rule_is_refused(self):
        with self.assertRaises(ValueError):
            changes.parse('go/*')


class Changed(unittest.TestCase):
    event = {'repository': {'full_name': 'aro/x'}, 'number': 7, 'before': 'a' * 40, 'after': 'b' * 40}

    def test_a_pull_request_gives_both_sides_of_a_rename(self):
        files = [[{'filename': 'go/new.go', 'previous_filename': 'rust/old.rs'}], [{'filename': 'x'}]]
        with mock.patch.object(changes, 'pages', return_value=files) as pages:
            self.assertEqual(changes.changed('pull_request', self.event), ['go/new.go', 'rust/old.rs', 'x'])
        pages.assert_called_once_with('repos/aro/x/pulls/7/files?per_page=100')

    def test_a_push_compares_before_and_after(self):
        with mock.patch.object(changes, 'request', return_value={'files': [{'filename': 'go/a.go'}]}) as request:
            self.assertEqual(changes.changed('push', self.event), ['go/a.go'])
        request.assert_called_once_with(f'repos/aro/x/compare/{"a" * 40}...{"b" * 40}')

    def test_a_new_branch_a_full_listing_and_other_events_are_unknown(self):
        self.assertIsNone(changes.changed('push', {**self.event, 'before': '0' * 40}))
        self.assertIsNone(changes.changed('push', {**self.event, 'forced': True}))
        self.assertIsNone(changes.changed('workflow_dispatch', self.event))
        for answer in ({'files': [{'filename': 'a'}] * 300}, {'status': 'ahead'}):
            with mock.patch.object(changes, 'request', return_value=answer):
                self.assertIsNone(changes.changed('push', self.event))
        with mock.patch.object(changes, 'pages', return_value=[[{'filename': 'a'}] * 3000]):
            self.assertIsNone(changes.changed('pull_request', self.event))


if __name__ == '__main__':
    unittest.main()
