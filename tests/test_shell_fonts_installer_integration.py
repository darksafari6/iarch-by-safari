# Copyright (C) 2026 Safari — GPL-3.0-or-later
"""Exercise the installer font step with a fake sudo and real font helper."""
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class InstallerFontStepTests(unittest.TestCase):
    def test_step_records_only_new_files_and_does_not_enable_shell(self):
        text = (ROOT / 'install.sh').read_text()
        start = text.index('install_dynamic_fonts() {')
        end = text.index('\n}', start) + 2
        function = text[start:end]
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp) / 'home'; home.mkdir()
            bin_dir = Path(temp) / 'bin'; bin_dir.mkdir()
            sudo = bin_dir / 'sudo'
            sudo.write_text('#!/bin/sh\nshift 2\nexec "$@"\n'); sudo.chmod(0o755)
            cache = bin_dir / 'fc-cache'; cache.write_text('#!/bin/sh\nexit 0\n'); cache.chmod(0o755)
            manifest = Path(temp) / 'manifest'
            script = '''set -eu
REPO_DIR=$1; ACTUAL_USER_HOME=$2; ACTUAL_USER=test; MANIFEST=$3
step_note() { :; }; step_skip() { echo "skip: $*" >&2; }
record_installed_file() { printf '%s\\n' "$1" >> "$MANIFEST"; }
''' + function + '\ninstall_dynamic_fonts\ninstall_dynamic_fonts\n'
            env = dict(os.environ, PATH=str(bin_dir) + os.pathsep + os.environ['PATH'])
            result = subprocess.run(['bash', '-c', script, 'test', str(ROOT), str(home), str(manifest)],
                                    env=env, text=True, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            paths = manifest.read_text().splitlines()
            self.assertEqual(len(paths), 8)
            self.assertEqual(len(set(paths)), 8)
            self.assertTrue(all(Path(p).is_file() for p in paths))
            self.assertFalse((home / '.config/iarch').exists())
