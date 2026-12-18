"""The release notes and checks, run against real temporary git repositories."""
import json
import os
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


class TagTest(unittest.TestCase):
    """tag.sh with CI skipped, in a clone of main whose origin takes the pushed tags."""

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        root = Path(self.dir.name)
        self.origin, self.clone = root / 'origin', root / 'clone'
        self.git = lambda *a, cwd=self.clone: run('git', '-c', 'core.hooksPath=/dev/null', '-c', 'user.name=t', '-c', 'user.email=t@t', *a, cwd=cwd)
        self.origin.mkdir()
        self.git('init', '-q', '-b', 'main', cwd=self.origin)
        (self.origin / 'CHANGELOG.md').write_text(CHANGELOG)
        self.git('add', '-A', cwd=self.origin); self.git('commit', '-qm', 'one', cwd=self.origin)
        self.git('config', 'receive.denyCurrentBranch', 'ignore', cwd=self.origin)
        run('git', 'clone', '-q', str(self.origin), str(self.clone))
        self.head = self.git('rev-parse', 'HEAD').stdout.strip()

    def tearDown(self):
        self.dir.cleanup()

    def tag(self, *tags, commit=None, ref='refs/heads/main', dry='false'):
        env = {'PATH': os.environ['PATH'], 'HOME': self.dir.name, 'GITHUB_REF': ref, 'GITHUB_SHA': self.head, 'DRY_RUN': dry,
               'GIT_AUTHOR_NAME': 't', 'GIT_AUTHOR_EMAIL': 't@t', 'GIT_COMMITTER_NAME': 't', 'GIT_COMMITTER_EMAIL': 't@t'}
        return subprocess.run([str(HERE / 'tag/tag.sh'), commit or self.head, 'CHANGELOG.md', '', *tags],
                              cwd=self.clone, env=env, text=True, capture_output=True)

    def origin_tags(self):
        return self.git('tag', cwd=self.origin).stdout.split()

    def test_pushes_every_tag_on_the_requested_commit(self):
        result = self.tag('v1.1.0', 'go/v1.1.0')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(sorted(self.origin_tags()), ['go/v1.1.0', 'v1.1.0'])
        self.assertEqual(self.git('rev-list', '-n1', 'go/v1.1.0', cwd=self.origin).stdout.strip(), self.head)

    def test_a_dry_run_tags_nothing(self):
        self.assertEqual(self.tag('v1.1.0', dry='true').returncode, 0)
        self.assertEqual(self.origin_tags(), [])

    def test_refuses_off_main_a_moved_main_an_existing_tag_or_no_notes(self):
        self.assertIn('from main', self.tag('v1.1.0', ref='refs/heads/feature').stderr)
        self.assertIn('Main moved', self.tag('v1.1.0', commit='0' * 40).stderr)
        self.git('tag', 'v1.0.0', cwd=self.origin)
        self.assertIn('already exists', self.tag('v1.0.0').stderr)
        self.assertIn('needs exactly one nonempty', self.tag('v2.0.0').stderr)
        self.assertEqual(self.origin_tags(), ['v1.0.0'])


class NpmTest(unittest.TestCase):
    """npm.sh against a fake npm on PATH that records what it was asked."""

    FAKE = """#!/bin/sh
case "$1" in
  --version) echo "${FAKE_NPM_VERSION:-11.21.3}" ;;
  view) [ -f "$FAKE_SERVED" ] && cat "$FAKE_SERVED" ;;
  publish) echo "$*" > "$FAKE_LOG"; [ -n "$FAKE_PUBLISHES" ] && cp "$FAKE_PUBLISHES" "$FAKE_SERVED" ;;
esac
"""

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.root = Path(self.dir.name)
        (self.root / 'bin').mkdir()
        fake = self.root / 'bin/npm'
        fake.write_text(self.FAKE)
        fake.chmod(0o755)
        self.served, self.log = self.root / 'served', self.root / 'log'

    def tearDown(self):
        self.dir.cleanup()

    def tarball(self, version):
        package = self.root / 'package'
        package.mkdir(exist_ok=True)
        (package / 'package.json').write_text(json.dumps({'name': '@aro/thing', 'version': version}))
        path = self.root / f'thing-{version}.tgz'
        run('tar', '-czf', str(path), '-C', str(self.root), 'package')
        digest = run('sh', '-c', f'openssl dgst -sha512 -binary "{path}" | openssl base64 -A').stdout
        integrity = self.root / 'integrity'
        integrity.write_text('sha512-' + digest)
        return path, integrity

    def publish(self, tag, tarball, publishes=None, npm='11.21.3'):
        env = {**os.environ, 'PATH': f'{self.root}/bin:{os.environ["PATH"]}', 'FAKE_SERVED': str(self.served),
               'FAKE_LOG': str(self.log), 'FAKE_PUBLISHES': str(publishes or ''), 'FAKE_NPM_VERSION': npm}
        return subprocess.run([str(HERE / 'npm/npm.sh'), tag, str(tarball)], env=env, text=True, capture_output=True)

    def test_publishes_a_release_under_latest_and_a_pre_release_under_next(self):
        for tag, dist in [('v1.2.0', 'latest'), ('v1.3.0-rc.1', 'next')]:
            self.served.unlink(missing_ok=True)
            tarball, integrity = self.tarball(tag[1:])
            result = self.publish(tag, tarball, publishes=integrity)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn(f'--tag {dist}', self.log.read_text())

    def test_refuses_a_tarball_of_another_version_or_an_old_npm(self):
        tarball, _ = self.tarball('1.2.0')
        self.assertIn('not the release', self.publish('v1.2.1', tarball).stderr)
        self.assertIn('too old', self.publish('v1.2.0', tarball, npm='11.5.0').stderr)
        self.assertFalse(self.log.exists())

    def test_a_rerun_stops_at_the_same_bytes_and_fails_on_different_ones(self):
        tarball, integrity = self.tarball('1.2.0')
        self.served.write_text(integrity.read_text())
        self.assertEqual(self.publish('v1.2.0', tarball).returncode, 0)
        self.served.write_text('sha512-other')
        self.assertIn('other contents', self.publish('v1.2.0', tarball).stderr)
        self.assertFalse(self.log.exists())


if __name__ == '__main__':
    unittest.main()
