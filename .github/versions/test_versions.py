import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from versions import newest, ready

SCRIPT = Path(__file__).resolve().parent / 'versions.py'


class ChangelogTest(unittest.TestCase):
    def test_newest_skips_unreleased(self):
        self.assertEqual(newest('# Changelog\n\n## Unreleased\n\n- x\n\n## v1.2.0\n\n- y\n'), 'v1.2.0')

    def test_ready_needs_text_under_unreleased_or_an_untagged_version(self):
        self.assertTrue(ready('## Unreleased\n\n- x\n\n## v1.0.0\n', ['v1.0.0']))
        self.assertFalse(ready('## Unreleased\n\n## v1.0.0\n\n- y\n', ['v1.0.0']))
        self.assertTrue(ready('## v1.1.0\n\n- x\n', ['v1.0.0']))
        self.assertFalse(ready('## v1.0.0\n\n- x\n', ['v1.0.0']))


class RepositoryTest(unittest.TestCase):
    """Runs the script in a scratch repository with one action that uses lib/."""

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.git('init', '-q')
        self.write('labels/action.yml', 'name: labels\n')
        self.write('labels/CHANGELOG.md', '# Changelog\n\n## v1.0.0\n\n- First.\n')
        self.write('lib/github.py', 'one\n')
        self.commit()
        self.git('tag', 'labels/v1.0.0')

    def tearDown(self):
        self.dir.cleanup()

    def git(self, *args):
        subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@localhost', '-c', 'core.hooksPath=/dev/null',
                        *args], cwd=self.dir.name, check=True, capture_output=True)

    def write(self, path, text):
        Path(self.dir.name, path).parent.mkdir(parents=True, exist_ok=True)
        Path(self.dir.name, path).write_text(text)

    def commit(self):
        self.git('add', '-A')
        self.git('commit', '-qm', 'change')

    def run_script(self, command):
        return subprocess.run(['python3', SCRIPT, command], cwd=self.dir.name, capture_output=True, text=True)

    def test_check_fails_when_shared_code_changed_without_a_changelog_line(self):
        self.write('lib/github.py', 'two\n')
        self.commit()
        self.assertIn('lib/github.py', self.run_script('check').stderr)
        self.write('labels/CHANGELOG.md', '# Changelog\n\n## Unreleased\n\n- Two.\n\n## v1.0.0\n\n- First.\n')
        self.commit()
        self.assertEqual(self.run_script('check').returncode, 0)

    def test_check_ignores_markdown_and_tests(self):
        self.write('labels/README.md', 'docs\n')
        self.write('labels/test_labels.py', 'test\n')
        self.commit()
        self.assertEqual(self.run_script('check').returncode, 0)

    def test_check_asks_only_the_action_whose_tool_moved(self):
        tools = {'zizmor': {'action': 'lint', 'version': '1'}, 'gitleaks': {'action': 'secrets', 'version': '1'}}
        for name in ('lint', 'secrets'):
            self.write(f'{name}/action.yml', f'name: {name}\n')
            self.write(f'{name}/CHANGELOG.md', '# Changelog\n\n## v1.0.0\n\n- First.\n')
        self.write('tools.json', json.dumps(tools))
        self.commit()
        self.git('tag', 'lint/v1.0.0')
        self.git('tag', 'secrets/v1.0.0')
        tools['zizmor']['version'] = '2'
        self.write('tools.json', json.dumps(tools))
        self.commit()
        problems = self.run_script('check').stderr
        self.assertIn('lint changed', problems)
        self.assertNotIn('secrets changed', problems)

    def test_pending_lists_only_untagged_versions(self):
        self.assertEqual(self.run_script('pending').stdout, '')
        self.write('labels/CHANGELOG.md', '# Changelog\n\n## v1.1.0\n\n- Two.\n\n## v1.0.0\n\n- First.\n')
        self.commit()
        self.assertEqual(self.run_script('pending').stdout, 'labels v1.1.0\n')


if __name__ == '__main__':
    unittest.main()
