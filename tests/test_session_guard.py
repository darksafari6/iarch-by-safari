# Copyright (C) 2026 Safari — GPL-3.0-or-later
"""Interrupted-session gates: synthetic journals, no desktop processes."""
import argparse
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from iarch.cli import (engine_state, session_guard, session_theme, shell_handoff, shell_switch,
                       theme, theme_engine, theme_pack_apply)
from tests.test_shell_handoff import FakeSession
from iarch.lib import session_lock, theme_transaction


class CrashHandler:
    def do(self, payload):
        raise SystemExit('simulated interruption')

    def verify(self, payload):
        return True

    def undo(self, payload):
        pass


class SessionGuardTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        self.env = {'HOME': str(root), 'IARCH_CONFIG_DIR': str(root / 'config'),
                    'IARCH_STATE_DIR': str(root / 'state')}
        self.root = root

    def crash_transaction(self):
        with self.assertRaises(SystemExit):
            theme_transaction.execute([('fake', {})], {'fake': CrashHandler()}, env=self.env)
        return next((self.root / 'state' / 'transactions').glob('*.json'))

    def assert_mutations_blocked(self, phrase):
        calls = [
            lambda: theme_pack_apply.apply(self.root / 'pack', lambda docs: [], env=self.env),
            lambda: theme_pack_apply.rollback(env=self.env),
            lambda: session_theme.apply_theme('forest-night', self.root / '.config', self.env),
            lambda: session_theme.render_active(self.root / '.config', self.env),
            lambda: theme.cmd_apply(argparse.Namespace(dry_run=False), self.env),
            lambda: shell_switch.switch('classic', self.env),
            lambda: shell_switch.verified_switch('classic', self.env),
            lambda: shell_switch.rollback(self.env),
        ]
        for call in calls:
            with self.subTest(call=call), self.assertRaisesRegex(session_guard.SessionBlocked, phrase):
                call()

    def test_interrupted_transaction_blocks_all_entry_points_until_recovered(self):
        journal = self.crash_transaction()
        before = journal.read_bytes()
        self.assert_mutations_blocked('unfinished theme transaction')
        self.assertEqual(before, journal.read_bytes())
        theme_transaction.recover(journal.stem, {'fake': CrashHandler()}, env=self.env)
        with session_lock.session_lock(self.env):
            session_guard.assert_ready(self.env)

    def test_direct_handoff_cannot_bypass_an_interrupted_theme_transaction(self):
        self.crash_transaction()
        fake = FakeSession()
        with self.assertRaisesRegex(shell_handoff.HandoffError, 'unfinished theme transaction'):
            shell_handoff.handoff('classic', 'dynamic', env=self.env, probe=fake,
                                  control=fake, clock=fake.clock, sleep=fake.sleep)
        self.assertEqual([11], fake.pids('classic'))
        self.assertEqual([], fake.pids('dynamic'))

    def test_interrupted_handoff_blocks_all_entry_points_without_overwriting(self):
        path = theme_engine.switch_record_path(self.env)
        state = {'schema_version': 2, 'phase': 'WAITING_CLAIM',
                 'previous_engine': 'classic', 'target_engine': 'dynamic'}
        engine_state.write_json(path, state)
        self.assert_mutations_blocked('iarch-shell-switch recover')
        self.assertEqual(state, json.loads(path.read_text()))

    def test_invalid_and_symlink_journals_fail_closed(self):
        path = theme_engine.switch_record_path(self.env)
        path.parent.mkdir(parents=True)
        path.write_text('broken')
        with self.assertRaisesRegex(session_guard.SessionBlocked, 'unreadable'):
            session_guard.assert_ready(self.env)
        path.unlink()
        path.symlink_to(self.root / 'missing')
        with self.assertRaisesRegex(session_guard.SessionBlocked, 'unsafe'):
            session_guard.assert_ready(self.env)

    def test_unreadable_transaction_directory_cannot_appear_empty(self):
        directory = self.root / 'state' / 'transactions'
        directory.mkdir(parents=True, mode=0o700)
        directory.chmod(0o300)
        self.addCleanup(directory.chmod, 0o700)
        with self.assertRaisesRegex(session_guard.SessionBlocked, 'transaction directory'):
            session_guard.assert_ready(self.env)

    def test_legacy_classic_renderers_refuse_dynamic_selection_before_writing(self):
        from iarch.cli import theme_records
        theme_records.write_selection({'schema_version': 1, 'id': 'dynamic-pack',
                                       'engine': 'dynamic', 'overrides': {}}, self.env)
        with self.assertRaisesRegex(session_theme.SessionThemeError, 'Dynamic theme'):
            session_theme.render_active(self.root / '.config', self.env)
        with self.assertRaisesRegex(theme.RefusedError, 'Dynamic theme'):
            theme.cmd_apply(argparse.Namespace(dry_run=False), self.env)
        self.assertFalse((self.root / '.config/noctalia').exists())

    def test_read_only_guard_does_not_create_a_journal(self):
        with session_lock.session_lock(self.env):
            session_guard.assert_ready(self.env)
        self.assertFalse((self.root / 'state' / 'transactions').exists())

    def test_terminal_and_legacy_handoffs_are_not_blocked(self):
        path = theme_engine.switch_record_path(self.env)
        for state in ({'schema_version': 1}, {'schema_version': 2, 'phase': 'VERIFIED'}):
            with self.subTest(state=state):
                engine_state.write_json(path, state)
                session_guard.assert_ready(self.env)

    def test_dry_runs_remain_read_only_when_recovery_is_needed(self):
        self.crash_transaction()
        with mock.patch.object(shell_switch, '_switch_locked', return_value={'verdict': 'dry-run'}) as switch:
            self.assertEqual('dry-run', shell_switch.verified_switch('classic', self.env, dry_run=True)['verdict'])
            switch.assert_called_once()
        with mock.patch.object(theme, '_cmd_apply_locked', return_value=0):
            self.assertEqual(0, theme.cmd_apply(argparse.Namespace(dry_run=True), self.env))


if __name__ == '__main__':
    unittest.main()
