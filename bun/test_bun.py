"""Tests for bun.sh: what it refuses before it downloads anything, and its pinned key."""
import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / 'bun.sh'


def run(version, system='Linux', arch='X64'):
    with tempfile.TemporaryDirectory() as temp:
        env = dict(os.environ, VERSION=version, VERSION_FILE='', RUNNER_OS=system, RUNNER_ARCH=arch,
                   RUNNER_TEMP=temp, GITHUB_PATH=str(Path(temp, 'path')))
        return subprocess.run(['sh', str(SCRIPT)], env=env, capture_output=True, text=True)


class Bun(unittest.TestCase):
    def test_a_version_that_would_change_the_download_address_is_refused(self):
        for version in ('1.2.3/../../../../evil/repo/releases/download/bun-v1.2.3', '1.2.3 4', 'latest', '1.2'):
            result = run(version)
            self.assertEqual(result.returncode, 1, version)
            self.assertIn('Expected a Bun version', result.stderr)

    def test_a_runner_bun_has_no_archive_for_is_refused(self):
        result = run('1.2.3', system='Windows')
        self.assertEqual(result.returncode, 1)
        self.assertIn('not Windows X64', result.stderr)

    def test_the_key_beside_the_script_is_the_one_it_pins(self):
        pinned = re.search(r'^SIGNER=(\w+)$', SCRIPT.read_text(), re.M).group(1)
        shown = subprocess.run(['gpg', '--show-keys', '--with-colons', str(SCRIPT.parent / 'key.asc')],
                               capture_output=True, text=True, check=True).stdout
        self.assertEqual(re.search(r'^fpr:+(\w+):', shown, re.M).group(1), pinned)


if __name__ == '__main__':
    unittest.main()
