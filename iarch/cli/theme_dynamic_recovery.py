# Copyright (C) 2026 Safari — GPL-3.0-or-later
"""Undo a journalled Dynamic apply, using only validated local snapshots.

Input: journal payload and an optional command runner. Output: restored files,
compositor and previous Dynamic theme, or an error that leaves recovery open.
"""
import base64
import hashlib
import json
import os
import tempfile
from pathlib import Path

from iarch.cli import engine_state, session_theme, theme_pack_apply, theme_records
from iarch.lib import compositor, configstore


def digest(data):
    return hashlib.sha256(data).hexdigest()


def verify_engine(name, env, run):
    """Require one identifiable engine and the matching notification owner."""
    state = engine_state.state(env, run=run)
    scans = state['engines']
    if any(not scans.get(engine, {}).get('searched') for engine in ('classic', 'dynamic')):
        raise RuntimeError('cannot inspect all shell processes')
    owner = state['notification']
    pids = scans.get(name, {}).get('pids', [])
    if (engine_state.running_ids(state) != [name] or len(pids) != 1
            or not owner.get('searched') or not owner.get('unique_name')
            or owner.get('pid') not in pids):
        raise RuntimeError(f'cannot verify sole {name} shell and notification owner')


def sync_restored(path):
    if path.is_file() and not path.is_symlink():
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    if path.parent.exists():
        configstore.sync_directory(path.parent)


def restore_entry(path, snapshot, mode=None):
    """Restore without following a leaf symlink and persist the directory entry."""
    kind, data, link = snapshot
    if kind == 'missing':
        path.unlink(missing_ok=True)
        if path.parent.exists():
            configstore.sync_directory(path.parent)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix='.' + path.name + '.recover-', dir=path.parent)
    tmp = Path(name)
    try:
        if kind == 'file':
            with os.fdopen(fd, 'wb') as handle:
                fd = None
                handle.write(data)
                handle.flush()
                if mode is not None:
                    os.fchmod(handle.fileno(), mode)
                os.fsync(handle.fileno())
        elif kind == 'symlink':
            os.close(fd)
            fd = None
            tmp.unlink()
            tmp.symlink_to(link)
        else:
            raise ValueError('invalid snapshot kind')
        os.replace(tmp, path)
        configstore.sync_directory(path.parent)
    finally:
        if fd is not None:
            os.close(fd)
        tmp.unlink(missing_ok=True)


def prepare(actions, snapshots, modes, previous, new_id, env, baseline, coordinated=False):
    record = theme_pack_apply._encode_snapshots(snapshots, modes, previous, new_id)
    original = record['after']
    expected = {}
    for kind, path, body in actions:
        path = Path(path)
        if not isinstance(body, str):
            raise theme_pack_apply.ApplyError('renderer supplied a non-text action')
        if kind in ('generated', 'generated-existing'):
            comparison = session_theme._with_generated_header(path, body)
            if path.is_file() and not path.is_symlink() and path.read_bytes() == comparison.encode():
                rendered = comparison
            elif path.suffix == '.json':
                rendered = comparison
            else:
                rendered = f'{session_theme.configstore.header_for(path)}\n{body}\n'
        else:
            # Preserving writes intentionally skip an already matching symlink.
            if path.is_file() and path.read_text(encoding='utf-8') == body:
                expected[str(path)] = original[str(path)]
                continue
            rendered = body
        mode = modes.get(path, 0o666 & ~0o022)
        expected[str(path)] = {'kind': 'file', 'sha256': digest(rendered.encode()), 'mode': mode}
    selection = {'schema_version': 1, 'id': new_id, 'engine': 'dynamic',
                 'overrides': previous['overrides']}
    path = theme_records.selection_path(env)
    expected[str(path)] = {'kind': 'file',
                           'sha256': digest((json.dumps(selection, indent=2) + '\n').encode()),
                           'mode': modes.get(path, 0o666 & ~0o022)}
    checkpoint = theme_pack_apply._checkpoint_path(env)
    if checkpoint.is_symlink() or (checkpoint.exists() and not checkpoint.is_file()):
        raise theme_pack_apply.ApplyError('unsafe Dynamic rollback checkpoint')
    old_checkpoint = checkpoint.read_bytes() if checkpoint.exists() else None
    checkpoint_mode = checkpoint.stat().st_mode & 0o7777 if old_checkpoint is not None else None
    next_record = dict(record, after=expected)
    expected_checkpoint = (json.dumps(next_record, indent=2) + '\n').encode()
    return {'record': record, 'expected': expected, 'original': original,
            'checkpoint': base64.b64encode(old_checkpoint).decode() if old_checkpoint is not None else None,
            'checkpoint_mode': checkpoint_mode, 'checkpoint_new_sha256': digest(expected_checkpoint),
            'baseline': baseline, 'coordinated': coordinated}


class DynamicApply:
    def __init__(self, env, run=None, forward=None):
        self.env, self.run, self.forward = env, run, forward

    def do(self, payload):
        if self.forward is None:
            raise RuntimeError('forward operation is unavailable during recovery')
        self.forward()

    def verify(self, payload):
        if self.forward is None:
            return False
        expected = payload['expected']
        if any(theme_pack_apply._fingerprint(Path(path)) != value for path, value in expected.items()):
            return False
        checkpoint = theme_pack_apply._checkpoint_path(self.env)
        return (checkpoint.is_file() and not checkpoint.is_symlink()
                and digest(checkpoint.read_bytes()) == payload['checkpoint_new_sha256'])

    def undo(self, payload):
        fields = {'record', 'expected', 'original', 'checkpoint', 'checkpoint_mode',
                  'checkpoint_new_sha256', 'baseline'}
        if (not isinstance(payload, dict) or set(payload) not in (fields, fields | {'coordinated'})
                or type(payload.get('coordinated', False)) is not bool):
            raise ValueError('invalid Dynamic recovery payload')
        record = payload['record']
        snapshots, modes = theme_pack_apply._decode_snapshots(record, self.env)
        original, expected = payload['original'], payload['expected']
        paths = {str(p) for p in snapshots}
        if not isinstance(original, dict) or not isinstance(expected, dict) or set(original) != paths or set(expected) != paths:
            raise ValueError('incomplete Dynamic recovery fingerprints')
        previous = record.get('previous')
        if not isinstance(previous, dict) or previous.get('engine') not in ('classic', 'dynamic') or not isinstance(previous.get('id'), str):
            raise ValueError('invalid previous theme')
        checkpoint = theme_pack_apply._checkpoint_path(self.env)
        if checkpoint.is_symlink() or (checkpoint.exists() and not checkpoint.is_file()):
            raise ValueError('unsafe Dynamic rollback checkpoint')
        saved = payload['checkpoint']
        old = base64.b64decode(saved, validate=True) if saved is not None else None
        mode = payload['checkpoint_mode']
        if (old is None and mode is not None) or (old is not None and (type(mode) is not int or not 0 <= mode <= 0o7777)):
            raise ValueError('invalid checkpoint snapshot')
        if checkpoint.exists():
            current = digest(checkpoint.read_bytes())
            if current not in {digest(old) if old is not None else None, payload['checkpoint_new_sha256']}:
                raise ValueError('rollback checkpoint changed; refusing to overwrite it')
        elif old is not None:
            raise ValueError('rollback checkpoint disappeared; refusing to overwrite it')
        for path in snapshots:
            actual = theme_pack_apply._fingerprint(path)
            if actual not in (original[str(path)], expected[str(path)]):
                raise ValueError(f'{path} changed since interruption; refusing to overwrite it')
        for path, snapshot in reversed(list(snapshots.items())):
            restore_entry(path, snapshot, modes.get(path))
        restore_entry(checkpoint, ('file', old, None) if old is not None else ('missing', None, None), mode)
        if previous['engine'] == 'dynamic':
            verify_engine('dynamic', self.env, self.run)
            if not theme_pack_apply._signal(previous['id'], self.run):
                raise RuntimeError('previous Dynamic theme could not be restored')
        baseline = payload['baseline']
        if not isinstance(baseline, list) or not all(isinstance(item, str) for item in baseline):
            raise ValueError('invalid compositor baseline')
        if not compositor.reload(run=self.run)['reloaded']:
            raise RuntimeError('compositor restore reload failed')
        errors = compositor.config_errors(run=self.run)
        if errors is None or compositor.new_errors(baseline, errors):
            raise RuntimeError('compositor could not verify restored configuration')
        if not (previous['engine'] == 'classic' and payload.get('coordinated', False)):
            verify_engine(previous['engine'], self.env, self.run)
