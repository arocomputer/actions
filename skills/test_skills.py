"""Tests for skills.py, with a folder standing in for each source repository."""
import shutil
import tempfile
import unittest
from pathlib import Path

import skills


def write(root, files):
    for path, text in files.items():
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        (root / path).write_text(text)


class Skills(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name, 'repository')
        self.source = Path(folder.name, 'source')
        write(self.source, {'note/skills/note/SKILL.md': 'one\n', 'note/skills/note/scripts/run.sh': 'run\n',
                            'pack/LICENSE': 'MIT\n'})
        write(self.root, {'.agents/skills/note/SKILL.md': 'one\n', '.agents/skills/note/scripts/run.sh': 'run\n',
                          '.agents/skills/other/LICENSE': 'MIT\n', '.agents/skills/other/local.yaml': 'kept\n'})
        self.entries = [{'from': 'aro/plugins', 'at': 'old',
                         'skills': {'note': 'note/skills/note', 'other/LICENSE': 'pack/LICENSE'}}]
        self.fetch = lambda source, commit, into: self.source

    def check(self):
        return skills.check(self.entries, self.root, fetch=self.fetch)

    def test_matching_copies_pass_and_a_file_entry_ignores_its_neighbours(self):
        self.assertEqual(self.check(), [])

    def test_an_edited_copy_an_extra_file_and_a_missing_file_are_each_named(self):
        write(self.root, {'.agents/skills/note/SKILL.md': 'edited\n', '.agents/skills/note/extra.md': 'x\n'})
        (self.root / '.agents/skills/note/scripts/run.sh').unlink()
        changed = ('SKILL.md', 'extra.md', 'scripts/run.sh')
        self.assertEqual(self.check(), [str(self.root / '.agents/skills/note' / name) for name in changed])

    def test_update_copies_what_changed_and_moves_the_pin(self):
        write(self.source, {'note/skills/note/SKILL.md': 'two\n'})
        shutil.rmtree(self.source / 'note/skills/note/scripts')
        names = skills.update(self.entries, self.root, fetch=self.fetch, head=lambda source: 'new')
        self.assertEqual(names, ['note'])
        self.assertEqual(self.entries[0]['at'], 'new')
        self.assertEqual((self.root / '.agents/skills/note/SKILL.md').read_text(), 'two\n')
        self.assertFalse((self.root / '.agents/skills/note/scripts').exists())
        self.assertEqual((self.root / '.agents/skills/other/local.yaml').read_text(), 'kept\n')

    def test_a_new_commit_that_changes_nothing_copied_leaves_the_pin(self):
        names = skills.update(self.entries, self.root, fetch=self.fetch, head=lambda source: 'new')
        self.assertEqual((names, self.entries[0]['at']), ([], 'old'))


if __name__ == '__main__':
    unittest.main()
