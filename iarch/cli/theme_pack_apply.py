# Copyright (C) 2026 Safari — GPL-3.0-or-later
"""Transactional dynamic-theme writes, with verified shell and compositor reloads.

Rendering is injected: callers must prepare the entire set of output actions
before this transaction begins. A missing IPC/compositor response is a failure,
not an implicit success. The transaction does not launch a shell.
"""
import base64
import copy
import hashlib
import json
import os
import re
import time
from pathlib import Path

from iarch.cli import engine_state, session_guard, session_theme, theme_engine, theme_records
from iarch.cli.theme_pack_validate import validate_pack
from iarch.lib import compositor, configstore, session_lock


class ApplyError(RuntimeError):
    """Apply failed; rollback failures are included in the message."""


def _signal(theme_id, run, no_transition=False):
    answer = theme_engine.ipc_call(theme_engine.IPC_TARGET_THEME,
                                   (theme_engine.IPC_FUNCTION_APPLY_IMMEDIATE if no_transition
                                    else theme_engine.IPC_FUNCTION_APPLY),
                                   (theme_id,), run=run)
    if answer is None or answer.timed_out or not answer.ok:
        return False
    # Exit zero means only that IPC was transported. A handler must explicitly
    # acknowledge the apply; an empty or negative reply is not verification.
    reply = answer.stdout.strip()
    match = re.fullmatch(r'pending:([1-9][0-9]{0,9})', reply)
    if match:
        # The shell validates asynchronously but cannot mutate its live state
        # until this caller explicitly commits the unique prepared request.
        token = match.group(1)
        deadline = time.monotonic() + 5.0
        while time.monotonic() < deadline:
            status = theme_engine.ipc_call(theme_engine.IPC_TARGET_THEME,
                                           theme_engine.IPC_FUNCTION_STATUS, (token,), run=run)
            if status is None or status.timed_out or not status.ok:
                return False
            state = status.stdout.strip()
            if state == 'ready':
                committed = theme_engine.ipc_call(theme_engine.IPC_TARGET_THEME,
                                                   theme_engine.IPC_FUNCTION_COMMIT, (token,), run=run)
                return (committed is not None and not committed.timed_out and committed.ok
                        and committed.stdout.strip().lower() == 'true')
            if state != 'pending':
                return False
            time.sleep(0.05)
        return False
    if reply.lower() in ('true', 'ok'):
        return True
    try:
        value = json.loads(reply)
    except ValueError:
        return False
    return isinstance(value, dict) and value.get('ok') is True and value.get('id') == theme_id


def _wait_session_window(run, seconds=5.0):
    """Wait for a themed backing window after coordinated theme commit.

    This does not prove that the compositor displayed a frame. A timeout is a
    transaction failure, so callers can restore the prior shell instead of
    publishing a selection that has no visible startup surface.
    """
    deadline = time.monotonic() + max(0.0, seconds)
    while True:
        answer = theme_engine.ipc_call(theme_engine.IPC_TARGET_THEME, 'sessionReady', run=run)
        if answer is not None and not answer.timed_out and answer.ok and answer.stdout.strip().lower() == 'true':
            return True
        if time.monotonic() >= deadline:
            return False
        time.sleep(min(0.05, max(0.0, deadline - time.monotonic())))


def _checkpoint_path(env):
    return configstore.state_dir(env) / 'theme-rollback.json'


def _fingerprint(path):
    """Describe the current target so rollback cannot overwrite later edits."""
    if path.is_symlink():
        return {'kind': 'symlink', 'target': os.readlink(path)}
    if not path.exists():
        return {'kind': 'missing'}
    if not path.is_file():
        raise ApplyError(f'not a regular file: {path}')
    return {'kind': 'file', 'sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
            'mode': path.stat().st_mode & 0o7777}


def _encode_snapshots(snapshots, modes, previous, applied_id):
    entries = []
    for path, (kind, data, link) in snapshots.items():
        entries.append({'path': str(path), 'kind': kind,
                        'data': base64.b64encode(data).decode('ascii') if data is not None else None,
                        'link': link, 'mode': modes.get(path)})
    return {'schema_version': 2, 'previous': previous, 'applied_id': applied_id,
            'files': entries, 'after': {str(p): _fingerprint(p) for p in snapshots}}


def _safe_target(path, env):
    """Keep writes in config roots even when an ancestor is a symlink."""
    path = Path(path)
    roots = (configstore.home_dir(env) / '.config', configstore.config_dir(env))
    if not path.is_absolute() or '..' in path.parts:
        return False
    for root in roots:
        if not root.is_absolute() or not path.is_relative_to(root) or path == root:
            continue
        try:
            # Resolve parents, but not the leaf: a leaf symlink is itself a
            # snapshot that can be restored without following its target.
            if path.parent.resolve().is_relative_to(root.resolve()):
                return True
        except (OSError, RuntimeError):
            return False
    return False


def _classic_shell_target(path, env):
    """Dynamic transactions must never modify Classic shell configuration."""
    home = configstore.home_dir(env)
    roots = [home / '.config' / 'noctalia']
    xdg = (env or os.environ).get('XDG_CONFIG_HOME')
    if xdg and Path(xdg).is_absolute():
        roots.append(Path(xdg) / 'noctalia')
    try:
        target = Path(path).resolve()
        return any(target.is_relative_to(root.resolve()) for root in roots)
    except (OSError, RuntimeError):
        return True


def _decode_snapshots(payload, env):
    if not isinstance(payload, dict) or payload.get('schema_version') != 2 or not isinstance(payload.get('files'), list):
        raise ApplyError('invalid rollback record')
    snapshots, modes = {}, {}
    for item in payload['files']:
        if not isinstance(item, dict) or set(item) != {'path', 'kind', 'data', 'link', 'mode'}:
            raise ApplyError('invalid rollback entry')
        path = Path(item['path'])
        if not _safe_target(path, env):
            raise ApplyError('rollback path outside configuration roots')
        if _classic_shell_target(path, env):
            raise ApplyError('dynamic rollback cannot modify Classic shell configuration')
        if path in snapshots or item['kind'] not in ('file', 'missing', 'symlink'):
            raise ApplyError('invalid rollback path or kind')
        try:
            data = base64.b64decode(item['data'], validate=True) if item['data'] is not None else None
        except (ValueError, TypeError) as exc:
            raise ApplyError('invalid rollback data') from exc
        if (item['kind'] == 'file' and data is None) or (item['kind'] != 'file' and data is not None):
            raise ApplyError('rollback entry data does not match kind')
        if item['kind'] == 'symlink' and not isinstance(item['link'], str):
            raise ApplyError('invalid rollback symlink')
        mode = item['mode']
        if mode is not None and (not isinstance(mode, int) or not 0 <= mode <= 0o7777):
            raise ApplyError('invalid rollback mode')
        snapshots[path] = (item['kind'], data, item['link'])
        if mode is not None:
            modes[path] = mode
    return snapshots, modes


def _restore_snapshots(snapshots, modes):
    failures = []
    for path, snapshot in reversed(list(snapshots.items())):
        try:
            session_theme._restore(path, snapshot)
            if path in modes:
                path.chmod(modes[path])
        except OSError as exc:
            failures.append(f'{path}: {exc}')
    return failures


def _transaction_lock(env):
    """Share the shell-switch lock with cooperating theme transactions."""
    return session_lock.session_lock(env)


def rollback(*, env=None, run=None):
    """Restore the last successful dynamic apply under the transaction lock."""
    with _transaction_lock(env):
        session_guard.assert_ready(env)
        return _rollback_locked(env=env, run=run)


def _rollback_locked(*, env=None, run=None):
    """Restore the last successful apply; recover the current state on failure."""
    env = os.environ if env is None else env
    checkpoint = _checkpoint_path(env)
    try:
        if checkpoint.is_symlink():
            raise ValueError('refusing a symlink rollback record')
        checkpoint_text = checkpoint.read_text(encoding='utf-8')
        payload = json.loads(checkpoint_text)
    except (OSError, ValueError) as exc:
        raise ApplyError(f'no readable rollback record: {exc}') from exc
    snapshots, modes = _decode_snapshots(payload, env)
    previous = payload.get('previous')
    if not isinstance(previous, dict) or previous.get('engine') not in ('classic', 'dynamic') or not isinstance(previous.get('id'), str):
        raise ApplyError('invalid previous selection')
    current_selection = theme_records.read_selection(env)
    after = payload.get('after')
    if (not isinstance(after, dict) or set(after) != {str(p) for p in snapshots}
            or not isinstance(payload.get('applied_id'), str)):
        raise ApplyError('rollback record has no complete post-apply state')
    if current_selection['engine'] != 'dynamic' or current_selection['id'] != payload['applied_id']:
        raise ApplyError('theme selection changed since apply; refusing stale rollback')
    for path in snapshots:
        if _fingerprint(path) != after[str(path)]:
            raise ApplyError(f'{path} changed since apply; refusing to overwrite it')
    from iarch.cli import theme_dynamic_recovery, theme_dynamic_rollback, theme_engine_transaction
    from iarch.lib import theme_transaction
    try:
        theme_dynamic_recovery.verify_engine('dynamic', env, run)
    except RuntimeError as exc:
        raise ApplyError(f'Dynamic shell ownership is not verified: {exc}') from exc
    baseline = compositor.config_errors(run=run)
    if baseline is None:
        raise ApplyError('cannot read compositor errors before rollback')
    current = {path: session_theme._snapshot(path) for path in snapshots}
    current_modes = {p: p.stat().st_mode & 0o7777 for p in current if not p.is_symlink() and p.is_file()}
    data = theme_dynamic_rollback.prepare(payload, current, current_modes, current_selection,
                                          checkpoint_text, checkpoint.stat().st_mode & 0o7777, baseline)
    handlers = {'dynamic_rollback': theme_dynamic_rollback.DynamicRollback(env, run),
                'engine_handoff': theme_engine_transaction.EngineHandoff(env, run)}
    steps = [('dynamic_rollback', data)]
    if previous['engine'] == 'classic':
        steps.append(('engine_handoff', {'old': 'dynamic', 'target': 'classic',
                                        'theme_id': current_selection['id'],
                                        'record': theme_engine_transaction.snapshot_record(env)}))
    try:
        theme_transaction.execute(steps, handlers, env=env)
    except theme_transaction.TransactionError as exc:
        raise ApplyError(f'{exc}; journal: {exc.journal_path}') from exc
    return {'verdict': 'rolled-back', 'id': previous['id']}


def recover(transaction_id, *, env=None, run=None):
    """Undo an interrupted Dynamic apply; never replay a forward operation."""
    from iarch.cli import (theme_classic_transaction, theme_dynamic_recovery,
                           theme_dynamic_rollback, theme_engine_transaction)
    from iarch.lib import theme_transaction
    env = os.environ if env is None else env
    try:
        result = theme_transaction.recover(transaction_id,
                   {'dynamic_apply': theme_dynamic_recovery.DynamicApply(env, run),
                    'dynamic_rollback': theme_dynamic_rollback.DynamicRollback(env, run),
                    'classic_apply': theme_classic_transaction.ClassicApply(env, run),
                    'engine_handoff': theme_engine_transaction.EngineHandoff(env, run)}, env=env)
    except theme_transaction.TransactionError as exc:
        raise ApplyError(f'{exc}; journal: {exc.journal_path}') from exc
    return {'id': result['id'], 'state': result['state']}


def apply(pack_path, render, *, env=None, run=None, play_sound=None, no_transition=False):
    """Apply one dynamic pack under the same lock as dynamic rollback."""
    with _transaction_lock(env):
        session_guard.assert_ready(env)
        if not engine_state.dynamic_engine_enabled(env):
            raise ApplyError('dynamic_engine_enabled is false; explicit opt-in is required')
        return _apply_locked(pack_path, render, env=env, run=run,
                             play_sound=play_sound, no_transition=no_transition)


def _apply_locked(pack_path, render, *, env=None, run=None, play_sound=None, no_transition=False):
    """Validate, render and apply one pack; restore bytes and reload on failure.

    ``render`` receives validated documents and returns session_theme action
    tuples (kind, path, body). It must be pure and must not write files. Only
    generated and preserving actions understood by the shared renderer are
    accepted. Exceptions before the first write leave the session untouched.
    """
    env = os.environ if env is None else env
    docs = validate_pack(pack_path)
    if docs['theme']['id'] == 'dynamic-reference':
        raise ApplyError('the reference pack cannot be applied')
    overrides = theme_records.read_overrides(env)
    effective = copy.deepcopy(docs)
    if overrides['accent'] is not None:
        effective['palette']['colors']['accent'] = overrides['accent']
    actions = list(render(effective))
    if not actions:
        raise ApplyError('renderer supplied no output actions')
    record_path = theme_records.selection_path(env)
    paths = [Path(item[1]) for item in actions]
    if any(not _safe_target(p, env) for p in paths + [record_path]):
        raise ApplyError('output path escapes configuration roots')
    if any(_classic_shell_target(p, env) for p in paths + [record_path]):
        raise ApplyError('dynamic themes cannot write Classic shell configuration')
    if len(set(paths)) != len(paths) or record_path in paths:
        raise ApplyError('duplicate output path')
    if any(item[0] not in ('generated', 'generated-existing', 'preserving') for item in actions):
        raise ApplyError('unknown output action')
    from iarch.cli import theme_dynamic_recovery, theme_engine_transaction
    previous = theme_records.read_selection(env)
    if previous['engine'] != 'dynamic' and not docs['layout']['surfaces']['bar']['enabled']:
        raise ApplyError('the Dynamic theme must enable its startup bar before switching engines')
    try:
        theme_dynamic_recovery.verify_engine(previous['engine'], env, run)
    except RuntimeError as exc:
        raise ApplyError(f'previous shell ownership is not verified: {exc}') from exc
    # A failed baseline probe means there is no way to tell whether a new error
    # appeared. Refuse before writing rather than treating that as an empty list.
    baseline = compositor.config_errors(run=run)
    if baseline is None:
        raise ApplyError('cannot read compositor errors before applying')
    snapshots = {p: session_theme._snapshot(p) for p in paths + [record_path]}
    modes = {p: p.stat().st_mode & 0o7777 for p in snapshots
             if not p.is_symlink() and p.is_file()}
    from iarch.lib import theme_transaction
    handoff = previous['engine'] != 'dynamic'
    payload = theme_dynamic_recovery.prepare(actions, snapshots, modes, previous, docs['theme']['id'], env,
                                             baseline, coordinated=handoff)
    changed = []

    def forward():
        nonlocal changed
        changed, _ = session_theme._apply_actions(actions, env, rollback_on_failure=False)
        if not _signal(docs['theme']['id'], run, no_transition):
            raise ApplyError('dynamic shell did not acknowledge the theme')
        if handoff:
            theme_dynamic_recovery.verify_engine('dynamic', env, run)
            if not _wait_session_window(run):
                raise ApplyError('dynamic shell did not create a visible backing window')
            # Ownership and process identity may change during the IPC wait.
            theme_dynamic_recovery.verify_engine('dynamic', env, run)
        reload_result = compositor.reload(run=run)
        if not reload_result['reloaded']:
            raise ApplyError('compositor reload failed')
        after = compositor.config_errors(run=run)
        if after is None:
            raise ApplyError('cannot read compositor errors after applying')
        fresh = compositor.new_errors(baseline, after)
        if fresh:
            raise ApplyError('compositor rejected theme: ' + '; '.join(fresh))
        theme_dynamic_recovery.verify_engine('dynamic', env, run)
        # Publish the selected theme only after the shell and compositor accepted it.
        theme_records.write_selection({'schema_version': 1, 'id': docs['theme']['id'],
                                       'engine': 'dynamic', 'overrides': previous['overrides']}, env)
        checkpoint = _encode_snapshots(snapshots, modes, previous, docs['theme']['id'])
        configstore.atomic_write(_checkpoint_path(env), json.dumps(checkpoint, indent=2) + '\n', validate_json=True, durable=True)
        for path in snapshots:
            theme_dynamic_recovery.sync_restored(path)

    handler = theme_dynamic_recovery.DynamicApply(env, run, forward)
    handlers = {'dynamic_apply': handler,
                'engine_handoff': theme_engine_transaction.EngineHandoff(env, run)}
    steps = ([('engine_handoff', {'old': previous['engine'], 'target': 'dynamic',
                                  'record': theme_engine_transaction.snapshot_record(env)})] if handoff else [])
    steps.append(('dynamic_apply', payload))
    try:
        theme_transaction.execute(steps, handlers, env=env)
    except theme_transaction.TransactionError as exc:
        hint = f'; journal: {exc.journal_path}' if exc.journal_path else ''
        raise ApplyError(f'{exc}{hint}') from exc
    # Sound is post-commit and nonessential; playback failure cannot undo a
    # verified theme or falsely report that rollback happened.
    sound_warning = None
    if play_sound is not None:
        try:
            play_sound(docs, Path(pack_path))
        except Exception as exc:
            sound_warning = str(exc)
    return {'id': docs['theme']['id'], 'changed': [str(p) for p in changed],
            'verdict': 'applied', 'sound_warning': sound_warning}
