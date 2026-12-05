# Copyright (C) 2026 Safari — GPL-3.0-or-later
"""Safe, idempotent user-font installation without session changes."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from iarch.cli import shell_fonts_install as fonts


class ShellFontsInstallTests(unittest.TestCase):
    def test_installs_fonts_and_licenses_then_is_idempotent(self):
        with tempfile.TemporaryDirectory() as temp:
            paths = fonts.install(temp)
            self.assertEqual(len(paths), 8)
            self.assertTrue(all(p.is_file() and p.stat().st_mode & 0o777 == 0o644 for p in paths))
            self.assertEqual(fonts.install(temp), [])
            self.assertFalse((Path(temp) / '.config/iarch/dynamic-engine.json').exists())

    def test_refuses_foreign_file_before_writing_any_asset(self):
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp) / '.local/share/fonts/iarch'
            directory.mkdir(parents=True)
            foreign = directory / 'iarch-mono.ttf'
            foreign.write_bytes(b'user font')
            with self.assertRaisesRegex(ValueError, 'refusing to overwrite'):
                fonts.install(temp)
            self.assertEqual(foreign.read_bytes(), b'user font')
            self.assertEqual(list(directory.iterdir()), [foreign])

    def test_refuses_symlink_and_parent_escape(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); outside = root / 'outside'; outside.mkdir()
            (root / '.local').symlink_to(outside, target_is_directory=True)
            with self.assertRaises(OSError): fonts.install(root)
            self.assertEqual(list(outside.iterdir()), [])
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp) / '.local/share/fonts/iarch'; directory.mkdir(parents=True)
            target = Path(temp) / 'target'; target.write_bytes(b'keep')
            (directory / 'iarch-ui.ttf').symlink_to(target)
            with self.assertRaises(OSError): fonts.install(temp)
            self.assertEqual(target.read_bytes(), b'keep')
        with self.assertRaises(ValueError): fonts.install('relative')

    def test_partial_failure_removes_only_this_attempts_files(self):
        with tempfile.TemporaryDirectory() as temp:
            original = os.link
            calls = []
            def failing_link(*args, **kwargs):
                calls.append(args)
                if len(calls) == 3:
                    raise OSError('injected failure')
                return original(*args, **kwargs)
            with mock.patch.object(fonts.os, 'link', side_effect=failing_link):
                with self.assertRaisesRegex(OSError, 'injected failure'):
                    fonts.install(temp)
            directory = Path(temp) / '.local/share/fonts/iarch'
            self.assertEqual(list(directory.iterdir()), [])


if __name__ == '__main__': unittest.main()
