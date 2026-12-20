"""The release notes and checks, run against real temporary git repositories."""
import hashlib
import json
import os
import subprocess
import tempfile
import textwrap
import unittest
from pathlib import Path

HERE = Path(__file__).parent
CHANGELOG = '# Changelog\n\n## v1.1.0 · 2027-02-01\n\nSecond.\n\n- Faster.\n\n## v1.0.0\n\nFirst.\n'
# One changelog for two clients: each section is headed by its whole tag.
SHARED = '# Changelog\n\n## go/Unreleased\n\nGo next.\n\n## ts/Unreleased\n\n## go/v1.1.0 · 2027-02-01\n\nGo second.\n\n## ts/v2.0.0 · 2027-01-01\n\nTs second.\n\n## v1.0.0\n\nFirst.\n'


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

    def test_a_tag_under_a_folder_reads_its_own_section_or_the_versions_without_one(self):
        self.assertEqual(self.notes('go/v1.1.0', SHARED).stdout, 'Go second.\n')
        self.assertEqual(self.notes('ts/v1.0.0', SHARED).stdout, 'First.\n')
        self.assertIn('"## v1.1.0" section', self.notes('ts/v1.1.0', SHARED).stderr)

    def test_a_missing_empty_or_repeated_section_fails(self):
        for tag, text in [('v2.0.0', CHANGELOG), ('v1.0.0', '## v1.0.0\n\n'), ('v1.0.0', '## v1.0.0\nA\n## v1.0.0\nB\n')]:
            self.assertNotEqual(self.notes(tag, text).returncode, 0, (tag, text))


class PublishTest(unittest.TestCase):
    """The publish step's own script, with a stand-in for gh that records its calls."""

    def publish(self, exists, tag='v1.0.0', title='', latest='', assets=''):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'app.tar.gz').write_text('app')
            gh = root / 'gh'
            (root / 'assets').write_text(assets)
            gh.write_text('#!/bin/sh\n[ "$2" = view ] && exit "$GH_VIEW"\n[ "$1" = api ] && exec cat assets\necho "$@" >> calls\n')
            gh.chmod(0o755)
            script = textwrap.dedent((HERE / 'publish/action.yml').read_text().split('      run: |\n')[1])
            env = {**os.environ, 'PATH': f'{root}:{os.environ["PATH"]}', 'GITHUB_REPOSITORY': 'o/r', 'GH_VIEW': '0' if exists else '1',
                   'TAG': tag, 'TITLE': title or tag, 'FILES': '*.tar.gz\n', 'NOTES': 'notes.md', 'LATEST': latest}
            result = subprocess.run(['bash', '-c', script], cwd=root, env=env, text=True, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            calls = root / 'calls'
            self.calls = calls.read_text().splitlines() if calls.exists() else []
            return [call.split()[1] for call in self.calls]

    def test_a_rerun_finishes_the_release_it_finds_instead_of_failing(self):
        self.assertEqual(self.publish(exists=False), ['create'])
        self.assertEqual(self.publish(exists=True), ['upload', 'edit'])

    def test_a_rerun_sends_only_the_files_that_are_missing_or_different(self):
        app = 'sha256:' + hashlib.sha256(b'app').hexdigest()
        self.assertEqual(self.publish(exists=True, assets=f'app.tar.gz {app}\n'), ['edit'])
        self.assertEqual(self.publish(exists=True, assets='app.tar.gz sha256:0\n'), ['upload', 'edit'])

    def test_a_tag_under_a_folder_takes_its_own_title_and_is_a_pre_release_by_its_version(self):
        self.publish(exists=False, tag='ts/v1.0.0', title='v1.0.0')
        self.assertIn('--title v1.0.0', self.calls[0])
        self.assertNotIn('--prerelease', self.calls[0])
        self.publish(exists=False, tag='ts/v1.0.0-rc.1')
        self.assertIn('--title ts/v1.0.0-rc.1', self.calls[0])
        self.assertIn('--prerelease', self.calls[0])

    def test_latest_is_githubs_choice_unless_set(self):
        self.publish(exists=False)
        self.assertNotIn('--latest', self.calls[0])
        self.publish(exists=False, tag='go/v1.0.0', latest='false')
        self.assertIn('--latest=false', self.calls[0])
        self.publish(exists=True, latest='true')
        self.assertIn('--latest=true', self.calls[-1])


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
        for tag in ('release-1', 'TS/v1.1.0', 'ts/release-1'):
            self.tag_in_clone(tag)
            self.assertIn("isn't a release tag", self.check(tag, 'on-main').stderr, tag)

    def test_a_tag_under_a_folder_is_checked_by_its_version(self):
        self.tag_in_clone('ts/v1.1.0')
        self.assertEqual(self.check('ts/v1.1.0', 'on-main').returncode, 0)


class MainTest(unittest.TestCase):
    """A clone of main whose origin takes pushes, with a fake gh that records what it was asked."""

    GH = '#!/bin/sh\ncase "$1 $2" in "pr list") cat "$FAKE_OPEN" 2> /dev/null || true ;; *) echo "$1 $2" >> "$FAKE_LOG"; printf "%s\\n" "$@" > "$FAKE_LOG.args" ;; esac\n'

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.root = Path(self.dir.name)
        self.origin, self.clone = self.root / 'origin', self.root / 'clone'
        self.git = lambda *a, cwd=self.clone: run('git', '-c', 'core.hooksPath=/dev/null', '-c', 'user.name=t', '-c', 'user.email=t@t', *a, cwd=cwd)
        self.git('init', '-q', '--bare', '-b', 'main', str(self.origin), cwd=self.root)
        self.git('clone', '-q', str(self.origin), str(self.clone), cwd=self.root)
        self.git('checkout', '-q', '-b', 'main')
        (self.root / 'bin').mkdir()
        (self.root / 'bin/gh').write_text(self.GH)
        (self.root / 'bin/gh').chmod(0o755)
        self.log, self.open = self.root / 'log', self.root / 'open'

    def tearDown(self):
        self.dir.cleanup()

    def main(self, changelog):
        """Puts a changelog on main."""
        (self.clone / 'CHANGELOG.md').write_text(changelog)
        self.git('add', '-A')
        self.git('commit', '-qm', 'change')
        self.git('push', '-q', 'origin', 'main')

    def script(self, name, *args, ref='refs/heads/main', branch='main', **more):
        env = {'PATH': f'{self.root}/bin:{os.environ["PATH"]}', 'HOME': self.dir.name, 'GITHUB_REF': ref, 'DEFAULT_BRANCH': branch,
               'FAKE_LOG': str(self.log), 'FAKE_OPEN': str(self.open),
               'GIT_AUTHOR_NAME': 't', 'GIT_AUTHOR_EMAIL': 't@t', 'GIT_COMMITTER_NAME': 't', 'GIT_COMMITTER_EMAIL': 't@t', **more}
        return subprocess.run([str(HERE / name), *args], cwd=self.clone, env=env, text=True, capture_output=True)

    def tags(self):
        return sorted(self.git('tag', cwd=self.origin).stdout.split())


class TagTest(MainTest):
    """tag.sh with CI skipped."""

    def tag(self, *also, name=''):
        return self.script('tag/tag.sh', 'CHANGELOG.md', '', *also, TAG_NAME=name)

    def test_tags_the_newest_version_and_then_leaves_it_alone(self):
        self.main('# Changelog\n\n## Unreleased\n\n' + CHANGELOG)
        result = self.tag('go/{tag}')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.tags(), ['go/v1.1.0', 'v1.1.0'])
        tagged = self.git('rev-list', '-n1', 'go/v1.1.0', cwd=self.origin).stdout
        self.assertEqual(tagged, self.git('rev-parse', 'HEAD').stdout)
        self.main('# Changelog\n\n## Unreleased\n\nMore.\n\n' + CHANGELOG)
        self.assertIn('already released', self.tag('go/{tag}').stdout)
        self.assertEqual(self.tags(), ['go/v1.1.0', 'v1.1.0'])

    def test_a_named_release_tag_replaces_the_bare_version(self):
        self.main(CHANGELOG)
        result = self.tag('go/{tag}', name='ts/{tag}')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.tags(), ['go/v1.1.0', 'ts/v1.1.0'])
        self.assertIn('ts/v1.1.0 is already released', self.tag('go/{tag}', name='ts/{tag}').stdout)

    def test_a_version_released_under_its_bare_tag_is_not_released_again_under_a_name(self):
        self.main(CHANGELOG)
        self.assertEqual(self.tag().returncode, 0)
        self.assertIn('v1.1.0 is already released', self.tag('go/{tag}', name='ts/{tag}').stdout)
        self.assertEqual(self.tags(), ['v1.1.0'])

    def test_a_shared_changelog_releases_only_the_sections_under_the_tags_folder(self):
        self.main(SHARED)
        self.assertEqual(self.tag(name='go/{tag}').returncode, 0)
        self.assertEqual(self.tag(name='ts/{tag}').returncode, 0)
        self.assertEqual(self.tags(), ['go/v1.1.0', 'ts/v2.0.0'])
        self.assertIn('No release yet', self.tag(name='py/{tag}').stdout)
        self.assertEqual(self.tags(), ['go/v1.1.0', 'ts/v2.0.0'])

    def test_a_changelog_with_no_version_yet_tags_nothing(self):
        self.main('# Changelog\n\n## Unreleased\n\nFirst.\n')
        self.assertEqual(self.tag().returncode, 0)
        self.assertEqual(self.tags(), [])

    def test_refuses_a_commit_off_main_or_a_version_without_notes(self):
        self.main('# Changelog\n\n## v2.0.0\n\n## v1.0.0\n\nFirst.\n')
        self.assertIn('needs exactly one nonempty', self.tag().stderr)
        (self.clone / 'CHANGELOG.md').write_text(CHANGELOG)
        self.git('commit', '-qam', 'not on main')
        self.assertIn("isn't on main", self.tag().stderr)
        self.assertEqual(self.tags(), [])

    def test_a_tag_that_cannot_be_pushed_leaves_none_behind(self):
        self.main(CHANGELOG)
        self.git('tag', 'go/v1.1.0', cwd=self.origin)
        self.assertNotEqual(self.tag('go/{tag}').returncode, 0)
        self.assertEqual(self.tags(), ['go/v1.1.0'])


class PrepareTest(MainTest):
    """prepare.sh, up to the pull request it asks gh for."""

    NOTES = '# Changelog\n\n## Unreleased\n\nFaster.\n\n## v1.0.0\n\nFirst.\n'

    def prepare(self, tag, *manifest, **options):
        result = self.script('prepare/prepare.sh', tag, 'CHANGELOG.md', *manifest, **options)
        self.git('checkout', '-q', '-f', 'main')
        return result

    def proposed(self, path, tag='v1.1.0'):
        return self.git('show', f'release/{tag}:{path}', cwd=self.origin).stdout

    def test_proposes_the_unreleased_notes_as_the_version(self):
        self.main(self.NOTES)
        result = self.prepare('v1.1.0')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertRegex(self.proposed('CHANGELOG.md'),
                         r'^# Changelog\n\n## Unreleased\n\n## v1\.1\.0 · \d{4}-\d\d-\d\d\n\nFaster\.\n\n## v1\.0\.0\n\nFirst\.\n$')
        self.assertEqual(self.log.read_text(), 'pr create\n')
        self.assertIn('\n\nFaster.\n\n', (self.root / 'log.args').read_text())

    def test_a_version_under_a_folder_takes_that_folders_unreleased_notes(self):
        (self.clone / 'package.json').write_text('{\n  "version": "1.0.0"\n}\n')
        self.main(SHARED)
        result = self.prepare('go/v1.2.0', 'package.json')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertRegex(self.proposed('CHANGELOG.md', 'go/v1.2.0'),
                         r'^# Changelog\n\n## go/Unreleased\n\n## ts/Unreleased\n\n## go/v1\.2\.0 · \d{4}-\d\d-\d\d\n\nGo next\.\n\n## go/v1\.1\.0 ')
        self.assertEqual(self.proposed('package.json', 'go/v1.2.0'), '{\n  "version": "1.2.0"\n}\n')
        self.assertIn('release: go/v1.2.0', (self.root / 'log.args').read_text())
        self.assertIn('needs exactly one nonempty', self.prepare('ts/v2.1.0').stderr)

    def test_another_clients_unreleased_notes_stay_put_even_before_any_release(self):
        self.main('# Changelog\n\n## go/Unreleased\n\nGo next.\n\n## ts/Unreleased\n\nTs next.\n')
        result = self.prepare('go/v1.0.0')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertRegex(self.proposed('CHANGELOG.md', 'go/v1.0.0'),
                         r'^# Changelog\n\n## go/Unreleased\n\n## ts/Unreleased\n\nTs next\.\n\n## go/v1\.0\.0 · \d{4}-\d\d-\d\d\n\nGo next\.\n\n?$')

    def test_releases_from_the_repositorys_default_branch(self):
        self.main(self.NOTES)
        self.assertIn('from trunk', self.prepare('v1.1.0', branch='trunk').stderr)
        self.assertEqual(self.prepare('v1.1.0', branch='trunk', ref='refs/heads/trunk').returncode, 0)
        self.assertIn('--base\ntrunk\n', (self.root / 'log.args').read_text())

    def test_sets_only_the_version_of_a_named_package(self):
        (self.clone / 'package.json').write_text('{\n  "name": "x",\n  "version": "1.0.0",\n  "files": ["a", "b"]\n}\n')
        self.main(self.NOTES)
        self.assertEqual(self.prepare('v1.1.0', 'package.json').returncode, 0)
        self.assertEqual(self.proposed('package.json'),
                         '{\n  "name": "x",\n  "version": "1.1.0",\n  "files": ["a", "b"]\n}\n')

    def test_again_rebuilds_the_branch_from_main_and_refreshes_its_pull_request(self):
        self.main(self.NOTES)
        self.prepare('v1.1.0')
        self.open.write_text('7\n')
        self.main(self.NOTES.replace('Faster.', 'Faster.\nSmaller.'))
        result = self.prepare('v1.1.0')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('Smaller.', self.proposed('CHANGELOG.md'))
        self.assertEqual(self.log.read_text(), 'pr create\napi -X\n')
        self.assertIn('Smaller.', (self.root / 'log.args').read_text())

    def test_refuses_a_bad_version_another_branch_no_notes_or_one_already_out(self):
        self.main(self.NOTES)
        self.assertIn("isn't a release tag", self.prepare('1.1').stderr)
        self.assertIn('from main', self.prepare('v1.1.0', ref='refs/heads/feature').stderr)
        self.assertIn('already has a v1.0.0 section', self.prepare('v1.0.0').stderr)
        self.git('tag', 'v1.1.0', cwd=self.origin)
        self.assertIn('already released', self.prepare('v1.1.0').stderr)
        self.main(CHANGELOG.replace('## v1.1.0', '## Unreleased\n\n## v1.1.0'))
        self.assertIn('needs exactly one nonempty', self.prepare('v1.2.0').stderr)
        self.assertFalse(self.log.exists())


class NpmTest(unittest.TestCase):
    """npm.sh against a fake npm on PATH that records what it was asked."""

    FAKE = """#!/bin/sh
case "$1" in
  --version) echo "${FAKE_NPM_VERSION:-11.21.3}" ;;
  view) echo look >> "$FAKE_LOG.looks"
        if [ -f "$FAKE_SERVED" ]; then cat "$FAKE_SERVED"
        elif [ -n "${FAKE_SLOW:-}" ] && [ -f "$FAKE_LOG" ] && [ "$(wc -l < "$FAKE_LOG.looks")" -gt "$FAKE_SLOW" ]; then cat "$FAKE_PUBLISHES"; fi ;;
  publish) echo "$*" > "$FAKE_LOG"; [ -n "${FAKE_SLOW:-}" ] || { [ -n "$FAKE_PUBLISHES" ] && cp "$FAKE_PUBLISHES" "$FAKE_SERVED"; } ;;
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

    def publish(self, tag, tarball, publishes=None, npm='11.21.3', **more):
        env = {**os.environ, 'PATH': f'{self.root}/bin:{os.environ["PATH"]}', 'FAKE_SERVED': str(self.served),
               'FAKE_LOG': str(self.log), 'FAKE_PUBLISHES': str(publishes or ''), 'FAKE_NPM_VERSION': npm, **more}
        return subprocess.run([str(HERE / 'npm/npm.sh'), tag, str(tarball)], env=env, text=True, capture_output=True)

    def test_publishes_a_release_under_latest_and_a_pre_release_under_next(self):
        for tag, dist in [('v1.2.0', 'latest'), ('v1.3.0-rc.1', 'next'), ('ts/v1.4.0', 'latest'), ('ts/v1.5.0-rc.1', 'next')]:
            self.served.unlink(missing_ok=True)
            tarball, integrity = self.tarball(tag.rsplit('v', 1)[1])
            result = self.publish(tag, tarball, publishes=integrity)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn(f'--tag {dist}', self.log.read_text())

    def test_waits_for_npm_to_serve_a_version_it_has_accepted(self):
        tarball, integrity = self.tarball('1.2.0')
        result = self.publish('v1.2.0', tarball, publishes=integrity, FAKE_SLOW='5', NPM_POLL='0')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('Published @aro/thing@1.2.0', result.stdout)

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
