import unittest
from triage import field, for_issue, for_pull_request, matches

CONFIG = {'areas': {'tui': {'paths': ['internal/tui/**']}, 'cli': {'paths': ['cmd/*/main.go']}},
          'platforms': ['macOS', 'Linux'], 'paths': {'security': ['internal/auth/**']}}


class GlobTest(unittest.TestCase):
    def test_double_star_spans_folders_and_single_star_does_not(self):
        self.assertTrue(matches('internal/tui/view/list.go', ['internal/tui/**']))
        self.assertTrue(matches('README.md', ['**/*.md']))
        self.assertTrue(matches('docs/a/b.md', ['**/*.md']))
        self.assertTrue(matches('cmd/drif/main.go', ['cmd/*/main.go']))
        self.assertFalse(matches('cmd/drif/x/main.go', ['cmd/*/main.go']))
        self.assertFalse(matches('internal/tuix/a.go', ['internal/tui/**']))


class PullRequestTest(unittest.TestCase):
    def test_areas_and_path_labels_come_from_changed_files(self):
        self.assertEqual(for_pull_request(CONFIG, 'fix: keys', ['internal/tui/keys.go', 'internal/auth/token.go']),
                         {'area: tui', 'security'})

    def test_an_area_with_its_own_prefix_is_the_label(self):
        config = {'areas': {'go: protocols': {'paths': ['go/**']}}}
        self.assertEqual(for_pull_request(config, 'fix: x', ['go/chat.go']), {'go: protocols'})
        self.assertEqual(for_issue(config, '### Area\n\nGo: protocols\n'), {'go: protocols'})

    def test_a_repository_can_change_or_turn_off_a_rule(self):
        config = {'rules': {'ci': {'label': 'infra', 'paths': ['ci/**']}, 'documentation': {'except': []}, 'breaking': False}}
        self.assertEqual(for_pull_request(config, 'ci!: x', ['ci/build.sh', '.github/workflows/ci.yml']), {'infra'})
        self.assertEqual(for_pull_request(config, 'release: v1', ['CHANGELOG.md']), {'documentation'})

    def test_workflow_changes_are_ci(self):
        self.assertEqual(for_pull_request(CONFIG, 'ci: x', ['.github/workflows/ci.yml']), {'ci'})

    def test_documentation_only_when_every_file_is_docs_and_not_the_changelog(self):
        self.assertIn('documentation', for_pull_request(CONFIG, 'docs: x', ['README.md', 'docs/install.md']))
        self.assertNotIn('documentation', for_pull_request(CONFIG, 'docs: x', ['README.md', 'cmd/drif/main.go']))
        self.assertNotIn('documentation', for_pull_request(CONFIG, 'release: v1', ['CHANGELOG.md']))

    def test_bang_in_a_conventional_title_is_breaking(self):
        self.assertIn('breaking', for_pull_request(CONFIG, 'feat(cli)!: drop --old', []))
        self.assertNotIn('breaking', for_pull_request(CONFIG, 'feat: wow!: really', []))


class IssueTest(unittest.TestCase):
    BODY = '### What happened?\n\nIt broke\n\n### Area\n\nTUI, nope\n\n### Platform\n\nmacOS\n'

    def test_form_answers_map_to_configured_labels_only(self):
        self.assertEqual(for_issue(CONFIG, self.BODY), {'area: tui', 'platform: macOS'})

    def test_a_repository_names_its_own_fields_and_labels(self):
        config = {'areas': {'Go': {'label': 'go'}}, 'platforms': {'macOS': {'label': 'mac'}},
                  'fields': {'area': 'Client', 'platform': 'Where?'}}
        self.assertEqual(for_issue(config, '### Client\n\nGo\n\n### Where?\n\nmacOS\n\n### Area\n\nGo\n'), {'go', 'mac'})

    def test_unanswered_fields_and_missing_bodies_give_nothing(self):
        self.assertEqual(field('### Area\n\n_No response_\n', 'Area'), [])
        self.assertEqual(for_issue(CONFIG, None), set())


if __name__ == '__main__':
    unittest.main()
