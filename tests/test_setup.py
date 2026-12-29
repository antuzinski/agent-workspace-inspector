from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import setup


class SetupTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.home = self.root / '.codex'
        self.files = setup.payload(None)
        quiet = redirect_stdout(io.StringIO())
        quiet.__enter__()
        self.addCleanup(quiet.__exit__, None, None, None)

    def apply(self):
        self.assertEqual(setup.install(self.home, self.files, True), 0)

    def backups(self):
        return {p.name for p in (self.home / '.codex-setup/backups').iterdir()}

    def test_round_trip(self):
        self.assertEqual(setup.install(self.home, self.files, False), 1)
        self.assertFalse(self.home.exists())
        self.apply()
        self.apply()
        self.assertEqual(setup.install(self.home, self.files, False), 0)
        first, = self.backups()
        self.files['AGENTS.md'] += b'\nExtra\n'
        self.apply()
        second, = self.backups() - {first}
        setup.rollback(self.home, second)
        self.assertEqual((self.home / 'AGENTS.md').read_bytes(), setup.payload(None)['AGENTS.md'])
        setup.rollback(self.home, first)
        self.assertFalse((self.home / 'AGENTS.md').exists())

    def test_local_policy(self):
        self.home.mkdir()
        original = self.files['AGENTS.md'] + b'\n## GitHub synchronization\nDevice\n'
        (self.home / 'AGENTS.md').write_bytes(original)
        self.apply()
        self.assertEqual((self.home / 'AGENTS.md').read_bytes(), original)

    def test_conflict_blocks_every_write(self):
        self.home.mkdir()
        (self.home / 'AGENTS.md').write_bytes(b'My instructions')
        self.assertEqual(setup.install(self.home, self.files, True), 2)
        self.assertEqual(list(self.home.iterdir()), [self.home / 'AGENTS.md'])

    def test_later_edits(self):
        self.apply()
        (self.home / 'AGENTS.md').write_bytes(b'My edits')
        with self.assertRaises(ValueError):
            setup.rollback(self.home, next(iter(self.backups())))
        self.assertEqual(setup.install(self.home, self.files, True), 2)
        self.assertEqual((self.home / 'AGENTS.md').read_bytes(), b'My edits')

    def test_interrupted_write(self):
        real = setup.write

        def fail(path, data):
            if path.name == 'sol-reviewer.toml' and data:
                raise OSError('disk full')
            real(path, data)

        with patch.object(setup, 'write', fail), self.assertRaises(OSError):
            self.apply()
        self.assertFalse((self.home / 'AGENTS.md').exists())
        self.assertFalse((self.home / setup.STATE).exists())

    def test_personal(self):
        key = 'agent-skills/sample/SKILL.md'
        path = self.root / 'payload' / key
        path.parent.mkdir(parents=True)
        path.write_bytes(b'local')
        manifest = self.root / 'manifest.json'
        manifest.write_text(json.dumps({key: setup.digest(b'local')}))
        self.files = setup.payload(self.root)
        self.apply()
        self.assertEqual((self.root / '.agents/skills/sample/SKILL.md').read_bytes(), b'local')
        path.write_bytes(b'drift')
        with self.assertRaises(ValueError):
            setup.payload(self.root)
        for name in ('config.toml', 'AGENTS.md', 'skills/../auth.json',
                     'tools/a/../../config.toml', 'Skills/clear-writing/SKILL.md'):
            manifest.write_text(json.dumps({name: '0'}))
            with self.assertRaises(ValueError):
                setup.payload(self.root)

    def test_symlink(self):
        self.home.mkdir()
        try:
            (self.home / 'tools').symlink_to(self.root, target_is_directory=True)
        except OSError:
            self.skipTest('No symlink privileges')
        with self.assertRaises(ValueError):
            self.apply()
        self.assertFalse((self.home / 'AGENTS.md').exists())
