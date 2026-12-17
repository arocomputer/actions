"""The release notes and checks, run against real temporary git repositories."""
import subprocess
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).parent
CHANGELOG = '# Changelog\n\n## v1.1.0 · 2027-02-01\n\nSecond.\n\n- Faster.\n\n## v1.0.0\n\nFirst.\n'


def run(*args, cwd=None):
    return subprocess.run(args, cwd=cwd, text=True, capture_output=True)


class NotesTest(unittest.TestCase):
    def notes(self, tag, text):
        with tempfile.NamedTemporaryFile('w', suffix='.md') as file:
            file.write(text)
            file.flush()
            return run(str(HERE / 'notes/notes.sh'), tag, file.name)

    def test_prints_only_the_tags_section_whatever_follows_its_heading(self):
        self.assertEqual(self.notes('v1.1.0', CHANGELOG).stdout, 'Second.\n\n- Faster.\n')
        self.assertEqual(self.notes('v1.0.0', CHANGELOG).stdout, 'First.\n')

    def test_a_missing_empty_or_repeated_section_fails(self):
        for tag, text in [('v2.0.0', CHANGELOG), ('v1.0.0', '## v1.0.0\n\n'), ('v1.0.0', '## v1.0.0\nA\n## v1.0.0\nB\n')]:
            self.assertNotEqual(self.notes(tag, text).returncode, 0, (tag, text))


class CheckTest(unittest.TestCase):
    """check.sh with CI skipped, against a clone whose origin has main."""

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        root = Path(self.dir.name)
        self.origin, self.clone = root / 'origin', root / 'clone'
        git = lambda *a, cwd=self.origin: run('git', '-c', 'core.hooksPath=/dev/null', '-c', 'user.name=t', '-c', 'user.email=t@t', *a, cwd=cwd)
        self.git = git
        self.origin.mkdir()
        git('init', '-q', '-b', 'main')
        (self.origin / 'CHANGELOG.md').write_text(CHANGELOG)
        (self.origin / 'app.txt').write_text('1')
        git('add', '-A'); git('commit', '-qm', 'one')
        run('git', 'clone', '-q', str(self.origin), str(self.clone))

    def tearDown(self):
        self.dir.cleanup()

    def check(self, tag, mode):
        return run(str(HERE / 'check/check.sh'), tag, mode, 'CHANGELOG.md', '', cwd=self.clone)

    def tag_in_clone(self, tag, *changes):
        for path, text in changes:
            (self.clone / path).write_text(text)
        if changes:
            self.git('commit', '-qam', 'release', cwd=self.clone)
        self.git('tag', tag, cwd=self.clone)

    def test_on_main_accepts_a_tag_on_main_and_refuses_one_off_it(self):
        self.tag_in_clone('v1.1.0')
        self.assertEqual(self.check('v1.1.0', 'on-main').returncode, 0)
        self.tag_in_clone('v1.0.0', ('app.txt', '2'))
        self.assertIn("isn't on main", self.check('v1.0.0', 'on-main').stderr)

    def test_release_commit_accepts_only_a_changelog_change_on_top_of_main(self):
        self.tag_in_clone('v1.2.0', ('CHANGELOG.md', CHANGELOG + '\n## v1.2.0\n\nThird.\n'))
        self.assertEqual(self.check('v1.2.0', 'release-commit').returncode, 0)
        self.git('reset', '-q', '--hard', 'origin/main', cwd=self.clone)
        self.tag_in_clone('v1.3.0', ('CHANGELOG.md', CHANGELOG + '\n## v1.3.0\n\nFourth.\n'), ('app.txt', '3'))
        self.assertIn('may only change CHANGELOG.md', self.check('v1.3.0', 'release-commit').stderr)

    def test_a_tag_without_notes_or_in_the_wrong_shape_fails(self):
        self.tag_in_clone('v9.0.0')
        self.assertIn('needs exactly one nonempty', self.check('v9.0.0', 'on-main').stderr)
        self.tag_in_clone('release-1')
        self.assertIn("isn't a release tag", self.check('release-1', 'on-main').stderr)


if __name__ == '__main__':
    unittest.main()
