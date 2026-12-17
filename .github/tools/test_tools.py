import unittest
from datetime import datetime, timezone
from tools import candidate, note

NOW = datetime(2027, 1, 20, tzinfo=timezone.utc)
TOOL = {'repository': 'o/t', 'version': '1.0.0', 'asset': 't_{version}_linux.tar.gz', 'sha256': 'old'}


def release(tag='v1.1.0', published='2027-01-01T00:00:00Z', digest='sha256:new', name='t_1.1.0_linux.tar.gz'):
    return {'tag_name': tag, 'published_at': published, 'prerelease': False,
            'assets': [{'name': 'other.zip', 'digest': 'sha256:x', 'browser_download_url': 'u0'},
                       {'name': name, 'digest': digest, 'browser_download_url': 'u1'}]}


class CandidateTest(unittest.TestCase):
    def test_takes_the_matching_assets_digest(self):
        self.assertEqual(candidate(TOOL, release(), NOW), ('1.1.0', 'u1', 'new'))

    def test_leaves_the_current_version_and_releases_younger_than_a_week(self):
        self.assertIsNone(candidate(TOOL, release(tag='v1.0.0'), NOW))
        self.assertIsNone(candidate(TOOL, release(published='2027-01-15T00:00:00Z'), NOW))

    def test_refuses_a_release_without_the_asset_or_its_digest(self):
        for r in (release(name='missing'), release(digest=None)):
            with self.assertRaises(ValueError):
                candidate(TOOL, r, NOW)


class NoteTest(unittest.TestCase):
    def test_adds_to_unreleased_making_it_above_the_latest_release(self):
        made = note('# Changelog\n\n## v1.0.0\n\nFirst.\n', ['Moves t.'])
        self.assertEqual(made, '# Changelog\n\n## Unreleased\n\n- Moves t.\n\n## v1.0.0\n\nFirst.\n')
        self.assertEqual(note(made, ['Moves u.']),
                         '# Changelog\n\n## Unreleased\n\n- Moves u.\n- Moves t.\n\n## v1.0.0\n\nFirst.\n')
