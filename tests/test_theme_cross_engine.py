# Copyright (C) 2026 Safari — GPL-3.0-or-later
"""Exercise transaction handoff and apply through fake processes and bus owners."""
import json
import shutil
import unittest
from pathlib import Path
from unittest import mock

from iarch.cli import (engine_state, session_theme, shell_handoff, shell_switch, theme_classic_transaction,
                       theme_dynamic_recovery, theme_engine, theme_pack_apply, theme_records)
from tests import session_fake
from iarch.lib import compositor

ROOT = Path(__file__).resolve().parents[1]


def pack_at(root):
    pack = root / 'example-pack'
    shutil.copytree(ROOT / 'data/themes/dynamic-reference', pack)
    for path in pack.rglob('*.json'):
        data = json.loads(path.read_text())
        data['id'] = 'example-pack'
        path.write_text(json.dumps(data))
    return pack


class CrossEngineApplyTests(unittest.TestCase):
    def test_programmatic_switch_and_rollback_use_verified_handoffs(self):
        with session_fake.environment() as env, session_fake.session(running={'noctalia': [111]}, auto_owner=True) as fake, session_fake.virtual_time():
            session_fake.install_shell(env)
            pack_at(Path(env['IARCH_CONFIG_DIR']) / 'themes')
            theme_records.write_selection({'schema_version': 1, 'id': 'example-pack',
                                           'engine': 'dynamic', 'overrides': {}}, env)
            args = dict(env=env, run=fake.run, spawn=fake.spawn, clock=fake.clock, sleep=fake.sleep)
            shell_switch.switch('dynamic', **args)
            self.assertEqual('VERIFIED', engine_state.switch_record(env)['phase'])
            self.assertEqual(1, len(fake.pids('quickshell')))
            shell_switch.rollback(**args)
            self.assertEqual('VERIFIED', engine_state.switch_record(env)['phase'])
            self.assertEqual(1, len(fake.pids('noctalia')))
            self.assertEqual([], fake.pids('quickshell'))

    def test_standalone_start_refuses_missing_selected_pack_before_stopping(self):
        with session_fake.environment() as env, session_fake.session(running={'noctalia': [111]}, auto_owner=True) as fake:
            session_fake.install_shell(env)
            with self.assertRaisesRegex(shell_switch.RefusedError, 'no valid selected Dynamic theme'):
                shell_switch.switch('dynamic', env=env, run=fake.run, spawn=fake.spawn,
                                    clock=fake.clock, sleep=fake.sleep)
            self.assertEqual([111], fake.pids('noctalia'))
            self.assertEqual([], fake.pids('quickshell'))

    def test_standalone_unready_theme_restores_classic(self):
        with session_fake.environment() as env, session_fake.session(running={'noctalia': [111]}, auto_owner=True, ipc_ok=False) as fake:
            session_fake.install_shell(env)
            pack_at(Path(env['IARCH_CONFIG_DIR']) / 'themes')
            theme_records.write_selection({'schema_version': 1, 'id': 'example-pack',
                                           'engine': 'dynamic', 'overrides': {}}, env)
            with self.assertRaisesRegex(shell_switch.RefusedError, 'readiness timed out'):
                shell_switch.switch('dynamic', env=env, run=fake.run, spawn=fake.spawn,
                                    clock=fake.clock, sleep=fake.sleep, budget=0.5)
            self.assertEqual(1, len(fake.pids('noctalia')))
            self.assertEqual([], fake.pids('quickshell'))
            self.assertEqual('FAILED_SAFE', engine_state.switch_record(env)['phase'])

    def test_classic_to_dynamic_handoff_commits_after_single_owner(self):
        with session_fake.environment() as env, session_fake.session(running={'noctalia': [111]}, auto_owner=True) as fake, session_fake.virtual_time():
            session_fake.install_shell(env)
            root = Path(env['HOME'])
            pack = pack_at(root)
            output = root / '.config/output.conf'
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_text('old\n')
            result = theme_pack_apply.apply(pack, lambda docs: [('preserving', output, 'new\n')], env=env, run=fake.run)
            self.assertEqual('applied', result['verdict'])
            self.assertEqual([], fake.pids('noctalia'))
            self.assertEqual(1, len(fake.pids('quickshell')))
            self.assertEqual('dynamic', theme_records.read_selection(env)['engine'])
            self.assertEqual('new\n', output.read_text())
            journal, = (Path(env['IARCH_STATE_DIR']) / 'transactions').glob('*.json')
            self.assertEqual('committed', json.loads(journal.read_text())['state'])
            self.assertEqual('rolled-back', theme_pack_apply.rollback(env=env, run=fake.run)['verdict'])
            self.assertEqual(1, len(fake.pids('noctalia')))
            self.assertEqual([], fake.pids('quickshell'))
            self.assertEqual('classic', theme_records.read_selection(env)['engine'])
            self.assertEqual('old\n', output.read_text())

    def test_reapplying_dynamic_theme_keeps_one_engine_and_closed_journals(self):
        with session_fake.environment() as env, session_fake.session(running={'noctalia': [111]}, auto_owner=True) as fake, session_fake.virtual_time():
            session_fake.install_shell(env)
            root = Path(env['HOME'])
            pack = pack_at(root)
            output = root / '.config/output.conf'
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_text('old\n')
            render = lambda docs: [('preserving', output, 'new\n')]
            for _ in range(2):
                self.assertEqual('applied', theme_pack_apply.apply(pack, render, env=env, run=fake.run)['verdict'])
            self.assertEqual(1, len(fake.pids('quickshell')))
            self.assertEqual([], fake.pids('noctalia'))
            journals = list((Path(env['IARCH_STATE_DIR']) / 'transactions').glob('*.json'))
            self.assertEqual(2, len(journals))
            self.assertTrue(all(json.loads(path.read_text())['state'] == 'committed' for path in journals))

    def test_dynamic_to_dynamic_ipc_failure_restores_previous_theme(self):
        with session_fake.environment() as env, session_fake.session(running={'quickshell': [222]}, auto_owner=True) as fake, session_fake.virtual_time():
            session_fake.install_shell(env)
            root = Path(env['HOME'])
            pack = pack_at(root)
            output = root / '.config/output.conf'
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_text('old\n')
            theme_records.write_selection({'schema_version': 1, 'id': 'previous-theme',
                                           'engine': 'dynamic', 'overrides': {}}, env)
            before = theme_records.selection_path(env).read_bytes()
            with mock.patch.object(theme_pack_apply, '_signal', side_effect=[False, True]):
                with self.assertRaisesRegex(theme_pack_apply.ApplyError, 'acknowledge'):
                    theme_pack_apply.apply(pack, lambda docs: [('preserving', output, 'new\n')], env=env, run=fake.run)
            self.assertEqual(before, theme_records.selection_path(env).read_bytes())
            self.assertEqual('old\n', output.read_text())
            self.assertEqual(1, len(fake.pids('quickshell')))
            journal, = (Path(env['IARCH_STATE_DIR']) / 'transactions').glob('*.json')
            self.assertEqual('rolled_back', json.loads(journal.read_text())['state'])

    def test_classic_to_dynamic_ipc_failure_restores_classic_owner_and_files(self):
        with session_fake.environment() as env, session_fake.session(running={'noctalia': [111]}, auto_owner=True, ipc_ok=False) as fake, session_fake.virtual_time():
            session_fake.install_shell(env)
            root = Path(env['HOME'])
            pack = pack_at(root)
            output = root / '.config/output.conf'
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_text('old\n')
            engine_state.write_engine_record('classic', None, when='2001-01-01T00:00:00Z', env=env)
            old_record = theme_engine.engine_record_path(env).read_bytes()
            with self.assertRaisesRegex(theme_pack_apply.ApplyError, 'acknowledge'):
                theme_pack_apply.apply(pack, lambda docs: [('preserving', output, 'new\n')], env=env, run=fake.run)
            self.assertEqual(old_record, theme_engine.engine_record_path(env).read_bytes())
            self.assertEqual(1, len(fake.pids('noctalia')))
            self.assertEqual([], fake.pids('quickshell'))
            self.assertEqual('classic', theme_records.read_selection(env)['engine'])
            self.assertEqual('old\n', output.read_text())
            journal, = (Path(env['IARCH_STATE_DIR']) / 'transactions').glob('*.json')
            self.assertEqual('rolled_back', json.loads(journal.read_text())['state'])

    def test_crash_at_each_handoff_phase_recovers_classic(self):
        for phase in ('STOPPING_OLD', 'WAITING_RELEASE', 'STARTING_NEW', 'WAITING_CLAIM', 'VERIFIED'):
            with self.subTest(phase=phase), session_fake.environment() as env, session_fake.session(running={'noctalia': [111]}, auto_owner=True) as fake, session_fake.virtual_time():
                session_fake.install_shell(env)
                root = Path(env['HOME'])
                pack = pack_at(root)
                output = root / '.config/output.conf'
                output.parent.mkdir(parents=True, exist_ok=True)
                output.write_text('old\n')
                original = shell_handoff._write
                def write(environ, state, current):
                    original(environ, state, current)
                    if current == phase:
                        raise SystemExit('crash at ' + phase)
                with mock.patch.object(shell_handoff, '_write', side_effect=write):
                    with self.assertRaises(SystemExit):
                        theme_pack_apply.apply(pack, lambda docs: [('preserving', output, 'new\n')], env=env, run=fake.run)
                journal, = (Path(env['IARCH_STATE_DIR']) / 'transactions').glob('*.json')
                result = theme_pack_apply.recover(journal.stem, env=env, run=fake.run)
                self.assertEqual('rolled_back', result['state'])
                self.assertEqual(1, len(fake.pids('noctalia')))
                self.assertEqual([], fake.pids('quickshell'))
                self.assertEqual('old\n', output.read_text())

    def test_classic_to_dynamic_recovery_across_apply_phases(self):
        from iarch.lib import configstore
        stages = ('files', 'ipc', 'reload', 'selection', 'checkpoint')
        for phase in stages:
            with self.subTest(phase=phase), session_fake.environment() as env, session_fake.session(running={'noctalia': [111]}, auto_owner=True) as fake, session_fake.virtual_time():
                session_fake.install_shell(env)
                root = Path(env['HOME'])
                pack = pack_at(root)
                output = root / '.config/output.conf'
                output.parent.mkdir(parents=True, exist_ok=True)
                output.write_text('old\n')
                if phase == 'files':
                    owner, name = session_theme, '_apply_actions'
                elif phase == 'ipc':
                    owner, name = theme_pack_apply, '_signal'
                elif phase == 'reload':
                    owner, name = compositor, 'reload'
                elif phase == 'selection':
                    owner, name = theme_records, 'write_selection'
                else:
                    owner, name = configstore, 'atomic_write'
                original = getattr(owner, name)
                def crash(*args, **kwargs):
                    result = original(*args, **kwargs)
                    if phase != 'checkpoint' or Path(args[0]).name == 'theme-rollback.json':
                        raise SystemExit('crash at ' + phase)
                    return result
                with mock.patch.object(owner, name, side_effect=crash):
                    with self.assertRaises(SystemExit):
                        theme_pack_apply.apply(pack, lambda docs: [('preserving', output, 'new\n')], env=env, run=fake.run)
                journal, = (Path(env['IARCH_STATE_DIR']) / 'transactions').glob('*.json')
                self.assertEqual('rolled_back', theme_pack_apply.recover(journal.stem, env=env, run=fake.run)['state'])
                self.assertEqual(1, len(fake.pids('noctalia')))
                self.assertEqual([], fake.pids('quickshell'))
                self.assertEqual('old\n', output.read_text())
                self.assertEqual('classic', theme_records.read_selection(env)['engine'])

    def test_interrupted_dynamic_rollback_restores_current_dynamic_theme(self):
        with session_fake.environment() as env, session_fake.session(running={'noctalia': [111]}, auto_owner=True) as fake, session_fake.virtual_time():
            session_fake.install_shell(env)
            root = Path(env['HOME'])
            pack = pack_at(root)
            output = root / '.config/output.conf'
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_text('old\n')
            theme_pack_apply.apply(pack, lambda docs: [('preserving', output, 'new\n')], env=env, run=fake.run)
            original = theme_dynamic_recovery.restore_entry
            crashed = [False]
            def restore(path, snapshot, mode=None):
                original(path, snapshot, mode)
                if not crashed[0]:
                    crashed[0] = True
                    raise SystemExit('crash during rollback')
            with mock.patch.object(theme_dynamic_recovery, 'restore_entry', side_effect=restore):
                with self.assertRaises(SystemExit):
                    theme_pack_apply.rollback(env=env, run=fake.run)
            journals = (Path(env['IARCH_STATE_DIR']) / 'transactions').glob('*.json')
            journal, = (path for path in journals if json.loads(path.read_text())['state'] == 'active')
            self.assertEqual('rolled_back', theme_pack_apply.recover(journal.stem, env=env, run=fake.run)['state'])
            self.assertEqual('dynamic', theme_records.read_selection(env)['engine'])
            self.assertEqual('new\n', output.read_text())
            self.assertEqual(1, len(fake.pids('quickshell')))
            self.assertEqual('rolled-back', theme_pack_apply.rollback(env=env, run=fake.run)['verdict'])
            self.assertEqual(1, len(fake.pids('noctalia')))

    def test_interrupted_dynamic_rollback_handoff_recovers_dynamic(self):
        with session_fake.environment() as env, session_fake.session(running={'noctalia': [111]}, auto_owner=True) as fake, session_fake.virtual_time():
            session_fake.install_shell(env)
            root = Path(env['HOME'])
            pack = pack_at(root)
            output = root / '.config/output.conf'
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_text('old\n')
            theme_pack_apply.apply(pack, lambda docs: [('preserving', output, 'new\n')], env=env, run=fake.run)
            original = shell_handoff._write
            def write(environ, state, phase):
                original(environ, state, phase)
                if state['previous_engine'] == 'dynamic' and phase == 'WAITING_CLAIM':
                    raise SystemExit('crash during rollback handoff')
            with mock.patch.object(shell_handoff, '_write', side_effect=write):
                with self.assertRaises(SystemExit):
                    theme_pack_apply.rollback(env=env, run=fake.run)
            journals = (Path(env['IARCH_STATE_DIR']) / 'transactions').glob('*.json')
            journal, = (path for path in journals if json.loads(path.read_text())['state'] == 'active')
            self.assertEqual('rolled_back', theme_pack_apply.recover(journal.stem, env=env, run=fake.run)['state'])
            self.assertEqual(1, len(fake.pids('quickshell')))
            self.assertEqual([], fake.pids('noctalia'))
            self.assertEqual('dynamic', theme_records.read_selection(env)['engine'])
            self.assertEqual('new\n', output.read_text())
            self.assertEqual('rolled_back', theme_pack_apply.recover(journal.stem, env=env, run=fake.run)['state'])

    def test_dynamic_to_classic_apply_switches_owner_and_commits(self):
        with session_fake.environment() as env, session_fake.session(running={'quickshell': [222]}, auto_owner=True) as fake, session_fake.virtual_time():
            session_fake.install_shell(env)
            root = Path(env['HOME'])
            theme_records.write_selection({'schema_version': 1, 'id': 'previous-theme',
                                           'engine': 'dynamic', 'overrides': {}}, env)
            self.assertEqual(0, session_theme.apply_theme('forest-night', root / '.config', env))
            self.assertEqual([], fake.pids('quickshell'))
            self.assertEqual(1, len(fake.pids('noctalia')))
            self.assertEqual('classic', theme_records.read_selection(env)['engine'])
            journal, = (Path(env['IARCH_STATE_DIR']) / 'transactions').glob('*.json')
            self.assertEqual('committed', json.loads(journal.read_text())['state'])
            self.assertEqual('rolled-back', theme_classic_transaction.rollback(env=env, run=fake.run)['verdict'])
            self.assertEqual([], fake.pids('noctalia'))
            self.assertEqual(1, len(fake.pids('quickshell')))
            self.assertEqual('dynamic', theme_records.read_selection(env)['engine'])

    def test_dynamic_to_classic_compositor_failure_restores_dynamic(self):
        with session_fake.environment() as env, session_fake.session(running={'quickshell': [222]}, auto_owner=True) as fake, session_fake.virtual_time():
            session_fake.install_shell(env)
            root = Path(env['HOME'])
            original = {'schema_version': 1, 'id': 'previous-theme', 'engine': 'dynamic', 'overrides': {}}
            theme_records.write_selection(original, env)
            before = theme_records.selection_path(env).read_bytes()
            with mock.patch.object(compositor, 'config_errors', side_effect=[[], ['new error'], []]):
                with self.assertRaisesRegex(session_theme.SessionThemeError, 'compositor verification failed'):
                    session_theme.apply_theme('forest-night', root / '.config', env)
            self.assertEqual([], fake.pids('noctalia'))
            self.assertEqual(1, len(fake.pids('quickshell')))
            self.assertEqual(before, theme_records.selection_path(env).read_bytes())
            journal, = (Path(env['IARCH_STATE_DIR']) / 'transactions').glob('*.json')
            self.assertEqual('rolled_back', json.loads(journal.read_text())['state'])

    def test_dynamic_to_classic_crash_restores_dynamic_and_bytes(self):
        with session_fake.environment() as env, session_fake.session(running={'quickshell': [222]}, auto_owner=True) as fake, session_fake.virtual_time():
            session_fake.install_shell(env)
            root = Path(env['HOME'])
            original_selection = {'schema_version': 1, 'id': 'previous-theme', 'engine': 'dynamic', 'overrides': {}}
            theme_records.write_selection(original_selection, env)
            old_bytes = theme_records.selection_path(env).read_bytes()
            original_write = theme_classic_transaction._write
            crashed = [False]
            def write(path, entry):
                original_write(path, entry)
                if path.is_relative_to(root) and not crashed[0]:
                    crashed[0] = True
                    raise SystemExit('crash while writing Classic files')
            with mock.patch.object(theme_classic_transaction, '_write', side_effect=write):
                with self.assertRaises(SystemExit):
                    session_theme.apply_theme('forest-night', root / '.config', env)
            journal, = (Path(env['IARCH_STATE_DIR']) / 'transactions').glob('*.json')
            self.assertEqual('rolled_back', theme_pack_apply.recover(journal.stem, env=env, run=fake.run)['state'])
            self.assertEqual([], fake.pids('noctalia'))
            self.assertEqual(1, len(fake.pids('quickshell')))
            self.assertEqual(old_bytes, theme_records.selection_path(env).read_bytes())
            self.assertFalse((root / '.config/hypr/generated/theme.lua').exists())

    def test_interrupted_reverse_handoff_can_be_recovered_again(self):
        with session_fake.environment() as env, session_fake.session(running={'noctalia': [111]}, auto_owner=True) as fake, session_fake.virtual_time():
            session_fake.install_shell(env)
            root = Path(env['HOME'])
            pack = pack_at(root)
            output = root / '.config/output.conf'
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_text('old\n')
            with mock.patch.object(theme_pack_apply, '_signal', side_effect=SystemExit('crash')):
                with self.assertRaises(SystemExit):
                    theme_pack_apply.apply(pack, lambda docs: [('preserving', output, 'new\n')], env=env, run=fake.run)
            journal, = (Path(env['IARCH_STATE_DIR']) / 'transactions').glob('*.json')
            original = shell_handoff._write
            def write(environ, state, phase):
                original(environ, state, phase)
                if state['previous_engine'] == 'dynamic' and phase == 'WAITING_CLAIM':
                    raise SystemExit('crash during reverse handoff')
            with mock.patch.object(shell_handoff, '_write', side_effect=write):
                with self.assertRaises(SystemExit):
                    theme_pack_apply.recover(journal.stem, env=env, run=fake.run)
            self.assertEqual('rolled_back', theme_pack_apply.recover(journal.stem, env=env, run=fake.run)['state'])
            self.assertEqual(1, len(fake.pids('noctalia')))
            self.assertEqual([], fake.pids('quickshell'))
            self.assertEqual('old\n', output.read_text())

    def test_crash_after_handoff_recovers_previous_engine(self):
        with session_fake.environment() as env, session_fake.session(running={'noctalia': [111]}, auto_owner=True) as fake, session_fake.virtual_time():
            session_fake.install_shell(env)
            root = Path(env['HOME'])
            pack = pack_at(root)
            output = root / '.config/output.conf'
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_text('old\n')
            with mock.patch.object(theme_pack_apply, '_signal', side_effect=SystemExit('crash')):
                with self.assertRaises(SystemExit):
                    theme_pack_apply.apply(pack, lambda docs: [('preserving', output, 'new\n')], env=env, run=fake.run)
            self.assertEqual([], fake.pids('noctalia'))
            journal, = (Path(env['IARCH_STATE_DIR']) / 'transactions').glob('*.json')
            self.assertEqual('rolled_back', theme_pack_apply.recover(journal.stem, env=env, run=fake.run)['state'])
            self.assertEqual(1, len(fake.pids('noctalia')))
            self.assertEqual([], fake.pids('quickshell'))
            self.assertEqual('old\n', output.read_text())
            self.assertEqual('rolled_back', theme_pack_apply.recover(journal.stem, env=env, run=fake.run)['state'])


if __name__ == '__main__':
    unittest.main()
