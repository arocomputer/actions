"""Describe Dependabot pull requests by what they update, once each, from any ecosystem."""
import tempfile
import unittest
from pathlib import Path
from updates import MARKER, describe, uses

ROLES = {'marked': 'Runtime', 'prettier': 'Development', 'actions/checkout': 'CI'}


def dependabot(*updates):
    names = ', '.join(f'[{n}](https://github.com/example/{n})' for n, *_ in updates)
    body = f'Bumps the dependencies group with {len(updates)} updates: {names}.\n\n'
    for name, old, new, *notes in updates:
        body += f'Updates `{name}` from {old} to {new}\n{"".join(notes)}\n'
    return (body + '\nDependabot will resolve any conflicts with this PR as long as you don\'t alter it yourself.\n'
            '\n---\n\n<details>\n<summary>Dependabot commands and options</summary>\n</details>\n')


def fold(title, text):
    return f'<details>\n<summary>{title}</summary>\n{text}\n</details>\n'


class DescribeTest(unittest.TestCase):
    def test_each_packages_notes_are_one_fold_without_its_commit_list(self):
        source = '<p><em>Sourced from <a href="https://github.com/example/marked/releases">marked\'s releases</a>.</em></p>\n'
        notes = fold('Release notes', source + fold('More', 'Inner.')) + fold('Commits', '<li>abc</li>') + '<br />\n'
        _, body = describe('Bump', dependabot(('marked', '1.0.0', '2.0.0', notes), ('prettier', '1.0.0', '1.0.1', fold('Commits', 'x'))), ROLES)
        self.assertIn('</summary>\n\n' + source + fold('More', 'Inner.').strip(), body)
        self.assertNotIn('<li>abc</li>', body)
        self.assertNotIn('<summary>prettier', body)
        self.assertIn('[marked 2.0.0](https://github.com/example/marked/releases)', body)

    def test_links_the_packages_of_every_ecosystem(self):
        both = (dependabot(('marked', '1.0.0', '1.0.1', fold('Release notes', 'Faster.'))).split('\nDependabot will')[0]
                + dependabot(('actions/checkout', '7.0.0', '7.0.1')))
        _, body = describe('Bump', both, ROLES)
        self.assertIn('[actions/checkout](https://github.com/example/actions/checkout)', body)
        self.assertNotIn('Bumps the', body)

    def test_grouped_update_lists_each_package_and_drops_dependabots_notes(self):
        notes = '<li>Additional commits viewable in <a href="https://github.com/markedjs/marked/compare/v18.0.11...v18.4.1">compare view</a></li>'
        title, body = describe('Bump the "dependencies" group with 1 update across multiple ecosystems',
                               dependabot(('marked', '18.0.11', '18.4.1', fold('Release notes', 'Faster.') + fold('Commits', notes)), ('prettier', '3.9.10', '3.9.11'),
                                          ('actions/checkout', '7.0.0', '7.0.1')), ROLES)
        self.assertEqual(title, 'chore(deps): update marked, prettier and actions/checkout')
        self.assertIn('| [marked](https://github.com/example/marked) | 18.0.11 → 18.4.1 | Minor | Runtime '
                      '| [Changes](https://github.com/markedjs/marked/compare/v18.0.11...v18.4.1) |', body)
        self.assertIn('| 3.9.10 → 3.9.11 | Patch | Development |', body)
        self.assertIn('| 7.0.0 → 7.0.1 | Patch | CI |', body)
        self.assertIn('<details><summary>marked 18.0.11 → 18.4.1</summary>', body)
        self.assertNotIn('Dependabot', body)

    def test_keeps_the_repositorys_title_prefix_and_flags_a_major_update(self):
        title, body = describe('build(deps-dev): bump marked from 18.4.1 to 19.0.0',
                               dependabot(('marked', '18.4.1', '19.0.0')), ROLES)
        self.assertEqual(title, 'build(deps-dev): update marked to 19.0.0')
        self.assertTrue(body.startswith(f'{MARKER}\n**Read the release notes before merging:** '
                                        '[marked 19.0.0](https://github.com/example/marked) can change behaviour'))

    def test_a_pinned_commit_is_shortened_and_has_no_release_type(self):
        a, b = 'a' * 40, 'b' * 40
        title, body = describe('Bump x', dependabot(('actions/checkout', a, b)), ROLES)
        self.assertEqual(title, 'chore(deps): update actions/checkout to bbbbbbb')
        self.assertIn('| aaaaaaa → bbbbbbb | — | CI |', body)

    def test_more_than_three_packages_are_counted_in_the_title(self):
        title, _ = describe('Bump', dependabot(*[(n, '1.0.0', '1.0.1') for n in 'abcde']), {})
        self.assertEqual(title, 'chore(deps): update a, b and 3 more')

    def test_leaves_its_own_a_rebasing_and_an_unrecognised_description_alone(self):
        _, body = describe('Bump', dependabot(('marked', '18.0.11', '18.4.1')), ROLES)
        self.assertIsNone(describe('Bump', body, ROLES))
        rebasing = '⚠️ **Dependabot is rebasing this PR** ⚠️\n\n---\n\n' + dependabot(('marked', '1.0.0', '1.0.1'))
        self.assertIsNone(describe('Bump', rebasing, ROLES))
        self.assertIsNone(describe('Bump', 'Something Dependabot has never written.', ROLES))


class UsesTest(unittest.TestCase):
    def test_reads_what_each_dependency_is_for_from_manifests_and_workflows(self):
        with tempfile.TemporaryDirectory() as root:
            root = Path(root)
            (root / 'package.json').write_text('{"dependencies": {"marked": "1"}, "devDependencies": {"prettier": "3"}}')
            (root / 'go.mod').write_text('module x\n\nrequire (\n\tgolang.org/x/term v0.1.0\n\tgolang.org/x/sys v0.2.0 // indirect\n)\n')
            (root / 'Cargo.toml').write_text('[dependencies]\nserde = "1"\n\n[dev-dependencies]\ninsta = "1"\n')
            (root / '.github/workflows').mkdir(parents=True)
            (root / '.github/workflows/ci.yml').write_text('steps:\n  - uses: actions/checkout@abc # v7\n')
            (root / 'node_modules/left').mkdir(parents=True)
            (root / 'node_modules/left/package.json').write_text('{"dependencies": {"hidden": "1"}}')
            self.assertEqual(uses(root), {
                'marked': 'Runtime', 'prettier': 'Development', 'golang.org/x/term': 'Runtime',
                'golang.org/x/sys': 'Indirect', 'serde': 'Runtime', 'insta': 'Development',
                'actions/checkout': 'CI'})

    def test_reads_python_manifests_whatever_way_a_name_is_spelled(self):
        with tempfile.TemporaryDirectory() as root:
            root = Path(root)
            (root / 'pyproject.toml').write_text(
                '[build-system]\nrequires = ["hatchling"]\n[project]\ndependencies = ["Typing_Extensions>=4; python_version<\'3.12\'", "httpx[http2]"]\n'
                '[dependency-groups]\ndev = ["pytest", {include-group = "lint"}]\nlint = ["ruff"]\n')
            (root / 'requirements.txt').write_text('# fonts\n-r other.txt\nfonttools==4.69.1\n')
            (root / 'requirements-dev.txt').write_text('mypy==1.0\n')
            (root / 'notes.txt').write_text('hello\n')
            roles = uses(root)
            self.assertEqual(roles, {'hatchling': 'Development', 'typing-extensions': 'Runtime', 'httpx': 'Runtime',
                                     'pytest': 'Development', 'ruff': 'Development', 'fonttools': 'Runtime', 'mypy': 'Development'})
            _, body = describe('Bump', dependabot(('typing_extensions', '4.0.0', '4.1.0')), roles)
            self.assertIn('| Runtime |', body)


if __name__ == '__main__':
    unittest.main()
