# Copyright (C) 2026 Safari — GPL-3.0-or-later
"""Journal the reversal of a Dynamic apply and recover an interrupted rollback.

Input: validated rollback checkpoint and current snapshots. Output: a verified
prior theme, or a guarded restoration of the Dynamic theme being rolled back.
"""
import base64
import hashlib
from pathlib import Path

from iarch.cli import theme_dynamic_recovery, theme_pack_apply
from iarch.lib import compositor, configstore


def _snapshot_fingerprint(snapshot, mode):
    kind, data, link = snapshot
    if kind == 'missing':
        return {'kind': 'missing'}
    if kind == 'symlink':
        return {'kind': 'symlink', 'target': link}
    if kind == 'file' and mode is not None:
        return {'kind': 'file', 'sha256': hashlib.sha256(data).hexdigest(), 'mode': mode}
    raise ValueError('invalid rollback file snapshot')


def prepare(checkpoint, current, current_modes, current_selection, checkpoint_text, checkpoint_mode, baseline):
    current_record = theme_pack_apply._encode_snapshots(current, current_modes, current_selection,
                                                         current_selection['id'])
    return {'checkpoint': checkpoint, 'current': current_record,
            'checkpoint_text': base64.b64encode(checkpoint_text.encode('utf-8')).decode(),
            'checkpoint_mode': checkpoint_mode, 'baseline': baseline}


class DynamicRollback:
    def __init__(self, env, run=None):
        self.env, self.run = env, run

    def _validate(self, payload):
        if not isinstance(payload, dict) or set(payload) != {'checkpoint', 'current', 'checkpoint_text', 'checkpoint_mode', 'baseline'}:
            raise ValueError('invalid Dynamic rollback transaction')
        old, old_modes = theme_pack_apply._decode_snapshots(payload['checkpoint'], self.env)
        current, current_modes = theme_pack_apply._decode_snapshots(payload['current'], self.env)
        if not old or set(old) != set(current):
            raise ValueError('Dynamic rollback snapshot paths differ')
        for path in old:
            _snapshot_fingerprint(old[path], old_modes.get(path))
            _snapshot_fingerprint(current[path], current_modes.get(path))
        previous = payload['checkpoint'].get('previous')
        selection = payload['current'].get('previous')
        if (not isinstance(previous, dict) or previous.get('engine') not in ('classic', 'dynamic')
                or not isinstance(previous.get('id'), str) or not isinstance(selection, dict)
                or selection.get('engine') != 'dynamic' or not isinstance(selection.get('id'), str)):
            raise ValueError('invalid Dynamic rollback selection')
        mode = payload['checkpoint_mode']
        if type(mode) is not int or not 0 <= mode <= 0o7777:
            raise ValueError('invalid Dynamic checkpoint mode')
        checkpoint_data = base64.b64decode(payload['checkpoint_text'], validate=True)
        baseline = payload['baseline']
        if not isinstance(baseline, list) or not all(isinstance(x, str) for x in baseline):
            raise ValueError('invalid compositor baseline')
        return old, old_modes, current, current_modes, previous, selection, checkpoint_data

    def _check(self, old, old_modes, current, current_modes, checkpoint_data):
        for path in old:
            now = theme_pack_apply._fingerprint(path)
            if now not in (_snapshot_fingerprint(old[path], old_modes.get(path)),
                           _snapshot_fingerprint(current[path], current_modes.get(path))):
                raise ValueError(f'{path} changed since rollback began; refusing to overwrite it')
        checkpoint = theme_pack_apply._checkpoint_path(self.env)
        if checkpoint.is_symlink() or (checkpoint.exists() and
                (not checkpoint.is_file() or checkpoint.read_bytes() != checkpoint_data)):
            raise ValueError('Dynamic rollback checkpoint changed')

    def _reload(self, baseline):
        if not compositor.reload(run=self.run)['reloaded']:
            raise RuntimeError('compositor reload failed during rollback')
        errors = compositor.config_errors(run=self.run)
        if errors is None or compositor.new_errors(baseline, errors):
            raise RuntimeError('compositor could not verify rollback')

    def do(self, payload):
        old, old_modes, current, current_modes, previous, _selection, checkpoint_data = self._validate(payload)
        self._check(old, old_modes, current, current_modes, checkpoint_data)
        checkpoint = theme_pack_apply._checkpoint_path(self.env)
        if not checkpoint.is_file() or checkpoint.is_symlink():
            raise ValueError('Dynamic rollback checkpoint disappeared')
        for path, snapshot in reversed(list(old.items())):
            theme_dynamic_recovery.restore_entry(path, snapshot, old_modes.get(path))
        if previous['engine'] == 'dynamic' and not theme_pack_apply._signal(previous['id'], self.run):
            raise RuntimeError('shell did not acknowledge rollback')
        self._reload(payload['baseline'])
        checkpoint = theme_pack_apply._checkpoint_path(self.env)
        checkpoint.unlink()
        configstore.sync_directory(checkpoint.parent)

    def verify(self, payload):
        old, modes, _current, _current_modes, _previous, _selection, _data = self._validate(payload)
        return (all(theme_pack_apply._fingerprint(path) == _snapshot_fingerprint(snapshot, modes.get(path))
                    for path, snapshot in old.items())
                and not theme_pack_apply._checkpoint_path(self.env).exists()
                and not theme_pack_apply._checkpoint_path(self.env).is_symlink())

    def undo(self, payload):
        old, old_modes, current, current_modes, _previous, selection, checkpoint_data = self._validate(payload)
        self._check(old, old_modes, current, current_modes, checkpoint_data)
        for path, snapshot in reversed(list(current.items())):
            theme_dynamic_recovery.restore_entry(path, snapshot, current_modes.get(path))
        checkpoint = theme_pack_apply._checkpoint_path(self.env)
        theme_dynamic_recovery.restore_entry(checkpoint, ('file', checkpoint_data, None), payload['checkpoint_mode'])
        theme_dynamic_recovery.verify_engine('dynamic', self.env, self.run)
        if not theme_pack_apply._signal(selection['id'], self.run):
            raise RuntimeError('Dynamic shell did not acknowledge rollback recovery')
        self._reload(payload['baseline'])
        theme_dynamic_recovery.verify_engine('dynamic', self.env, self.run)
