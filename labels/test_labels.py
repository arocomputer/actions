import json
import unittest
from pathlib import Path
from labels import plan, renames, wanted

SHARED = json.loads((Path(__file__).parent / 'set.json').read_text())
CONFIG = {'areas': {'tui': {'description': 'The terminal interface', 'paths': ['internal/tui/**']}},
          'platforms': ['macOS']}


def run(existing, in_use=()):
    return plan(existing, wanted(SHARED, CONFIG), renames(SHARED, CONFIG), SHARED['retired'], set(in_use))


def current():
    """A repository already matching the set."""
    return {name: tuple(value) for name, value in wanted(SHARED, CONFIG).items()}


class PlanTest(unittest.TestCase):
    def test_a_repository_in_line_needs_nothing_and_unknown_labels_stay(self):
        self.assertEqual(run({**current(), 'my own label': ('123456', '')}), [])

    def test_creates_areas_and_platforms_in_their_own_colors(self):
        existing = current(); del existing['area: tui']; del existing['platform: macOS']
        self.assertEqual(run(existing), [
            ('create', 'area: tui', {'name': 'area: tui', 'color': 'f778ba', 'description': 'The terminal interface'}),
            ('create', 'platform: macOS', {'name': 'platform: macOS', 'color': 'bf3989', 'description': 'Happens only on macOS'})])

    def test_renames_in_place_then_recolors(self):
        existing = current(); del existing['ci']; existing['github_actions'] = ('000000', 'Pull requests that update GitHub Actions code')
        steps = run(existing)
        self.assertEqual(steps[0], ('update', 'github_actions', {'new_name': 'ci'}))
        self.assertEqual(steps[1][0:2], ('update', 'ci'))
        self.assertEqual(steps[1][2]['color'], '3d5a80')

    def test_old_style_area_becomes_spaced(self):
        existing = current(); del existing['area: tui']; existing['area:tui'] = ('5319e7', '')
        self.assertEqual(run(existing)[0], ('update', 'area:tui', {'new_name': 'area: tui'}))

    def test_deletes_retired_labels_unless_still_in_use(self):
        existing = {**current(), 'question': ('d876e3', ''), 'wontfix': ('ffffff', '')}
        self.assertEqual(run(existing, in_use={'question'}), [('delete', 'wontfix', None)])

    def test_an_old_name_whose_new_name_exists_is_deleted(self):
        existing = {**current(), 'github_actions': ('000000', '')}
        self.assertEqual(run(existing), [('delete', 'github_actions', None)])

    def test_area_names_must_be_lowercase(self):
        with self.assertRaises(ValueError):
            wanted(SHARED, {'areas': {'TUI': {}}})

    def test_an_area_with_its_own_prefix_is_the_label(self):
        config = {'areas': {'go: protocols': {}, 'fixtures': {}}}
        labels = wanted(SHARED, config)
        self.assertIn('go: protocols', labels)
        self.assertNotIn('area: go: protocols', labels)
        self.assertEqual(renames(SHARED, config).get('area:fixtures'), 'area: fixtures')
        self.assertNotIn('area:go: protocols', renames(SHARED, config))

    def test_a_prefixed_area_cannot_take_a_shared_label_or_a_malformed_prefix(self):
        for name in ('status: ready', 'Go: protocols', 'go:protocols', 'go: ts: x'):
            with self.assertRaises(ValueError, msg=name):
                wanted(SHARED, {'areas': {name: {}}})

    def test_an_area_or_platform_can_give_its_own_label_and_keeps_its_issues(self):
        config = {'areas': {'Fixtures': {'label': 'fixtures'}}, 'platforms': {'macOS': {'label': 'mac'}, 'Linux': {}}}
        labels = wanted(SHARED, config)
        self.assertTrue({'fixtures', 'mac', 'platform: Linux'} <= set(labels))
        self.assertEqual(labels['mac'][0], SHARED['platforms']['macOS'])
        renamed = renames(SHARED, config)
        self.assertEqual((renamed['area: Fixtures'], renamed['platform: macOS']), ('fixtures', 'mac'))

    def test_two_areas_cannot_share_a_label(self):
        with self.assertRaises(ValueError):
            wanted(SHARED, {'areas': {'a': {'label': 'x'}, 'b': {'label': 'x'}}})

    def test_a_rule_must_use_a_label_the_repository_has(self):
        wanted(SHARED, {'rules': {'ci': {'label': 'dependencies'}, 'breaking': False}})
        for rules in ({'ci': {'label': 'nope'}}, {'typo': False}):
            with self.assertRaises(ValueError):
                wanted(SHARED, {'rules': rules})

    def test_each_area_takes_the_next_palette_color_unless_it_names_one(self):
        areas = {'a': {}, 'b': {}, 'c': {'color': 'ABCDEF'}}
        colors = [wanted(SHARED, {'areas': areas})[f'area: {n}'][0] for n in 'abc']
        self.assertEqual(colors, [SHARED['areas'][0], SHARED['areas'][1], 'abcdef'])


if __name__ == '__main__':
    unittest.main()
