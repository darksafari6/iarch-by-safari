# Copyright (C) 2026 Safari — GPL-3.0-or-later
"""Stage Classic projections and restore them from a durable transaction journal.

Inputs: Classic theme, configuration roots and optional command runner. Outputs:
verified local file changes, or idempotent, guarded recovery of prior bytes.
"""
import base64
import contextlib
import io
import json
import os
import tempfile
from pathlib import Path

from iarch.cli import session_theme, theme_dynamic_recovery, theme_pack_apply, theme_records
from iarch.lib import compositor, configstore, runner, theme_transaction


def _roots(config_home, env):
    home = configstore.home_dir(env)
    config = configstore.config_dir(env)
    roots = (Path(config_home), config, home / '.local/share/sounds/iarch-session')
    for root in roots:
        if not root.is_absolute() or '..' in root.parts:
            raise session_theme.SessionThemeError('Classic transaction roots must be absolute and normalized')
    return roots


def _allowed(path, roots):
    if not path.is_absolute() or '..' in path.parts:
        return False
    try:
        return any(path != root and path.is_relative_to(root)
                   and path.parent.resolve().is_relative_to(root.resolve()) for root in roots)
    except (OSError, RuntimeError):
        return False


def _encode(path):
    kind, data, link = session_theme._snapshot(path)
    if kind == 'missing' and path.exists():
        raise ValueError(f'not a regular file or symlink: {path}')
    mode = path.stat().st_mode & 0o7777 if kind == 'file' else None
    return {'kind': kind, 'data': base64.b64encode(data).decode() if data is not None else None,
            'link': link, 'mode': mode}


def _decode(entry):
    if not isinstance(entry, dict) or set(entry) != {'kind', 'data', 'link', 'mode'}:
        raise ValueError('invalid Classic snapshot')
    kind, data, link, mode = entry['kind'], entry['data'], entry['link'], entry['mode']
    if kind == 'file':
        if not isinstance(data, str) or link is not None or type(mode) is not int or not 0 <= mode <= 0o7777:
            raise ValueError('invalid Classic file snapshot')
        return (kind, base64.b64decode(data, validate=True), None), mode
    if kind == 'symlink' and data is None and isinstance(link, str) and mode is None:
        return (kind, None, link), None
    if kind == 'missing' and data is None and link is None and mode is None:
        return (kind, None, None), None
    raise ValueError('invalid Classic snapshot kind')


def _write(path, entry):
    snapshot, mode = _decode(entry)
    theme_dynamic_recovery.restore_entry(path, snapshot, mode)


def _map_path(path, mappings):
    for source, target in mappings:
        if path == source or path.is_relative_to(source):
            return target / path.relative_to(source)
    raise ValueError(f'cannot stage path: {path}')


def _unmap_link(link, mappings):
    target = Path(link)
    if not target.is_absolute():
        return link
    for source, staged in mappings:
        if target == staged or target.is_relative_to(staged):
            return str(source / target.relative_to(staged))
    return link


def stage(theme_id, config_home, env):
    """Render against copied inputs in a temporary home; never mutate real paths."""
    config_home = Path(config_home)
    roots = _roots(config_home, env)
    pack = session_theme.load_theme(theme_id)
    actions = session_theme._build_actions(pack, config_home, env)
    choice = session_theme.choice_path(env)
    config = configstore.config_dir(env)
    home = configstore.home_dir(env)
    paths = [Path(a[1]) for a in actions] + [choice, configstore.user_path('settings', env),
             config / 'sounds/active-notify.ogg', config / 'sounds/active-urgent.ogg',
             home / '.local/share/sounds/iarch-session/index.theme',
             home / '.local/share/sounds/iarch-session/stereo/message-new-instant.ogg']
    paths = list(dict.fromkeys(paths))
    if any(not _allowed(path, roots) for path in paths):
        raise session_theme.SessionThemeError('Classic output escapes its configuration roots')
    before = {str(path): _encode(path) for path in paths}
    with tempfile.TemporaryDirectory(prefix='iarch-classic-stage-') as temporary:
        stage_home = Path(temporary) / 'home'
        staged_config_home = stage_home / 'config'
        staged_user = (staged_config_home / config.relative_to(config_home)
                       if config == config_home or config.is_relative_to(config_home)
                       else stage_home / 'user-config')
        staged_sound = stage_home / '.local/share/sounds/iarch-session'
        mappings = sorted([(config_home, staged_config_home), (config, staged_user),
                           (roots[2], staged_sound)], key=lambda pair: len(pair[0].parts), reverse=True)
        stage_env = dict(env, HOME=str(stage_home), IARCH_CONFIG_DIR=str(staged_user),
                         IARCH_STATE_DIR=str(stage_home / 'state'))
        for path in paths:
            _write(_map_path(path, mappings), before[str(path)])
        # No shell, compositor, wallpaper or sound playback runs in staging.
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            session_theme._apply_theme_locked(theme_id, staged_config_home, stage_env, no_reload=True)
        after = {}
        for path in paths:
            entry = _encode(_map_path(path, mappings))
            if entry['kind'] == 'symlink':
                entry['link'] = _unmap_link(entry['link'], mappings)
            after[str(path)] = entry
    return pack, before, after


def _reload(env, run, baseline):
    if not compositor.reload(run=run)['reloaded']:
        raise RuntimeError('Classic compositor reload failed')
    errors = compositor.config_errors(run=run)
    if errors is None or compositor.new_errors(baseline, errors):
        raise RuntimeError('Classic compositor verification failed')
    answer = (run or runner.run)(('noctalia', 'msg', 'config-reload'), session_theme.CONFIG_TIMEOUT)
    if answer is None or answer.timed_out or not answer.ok:
        raise RuntimeError('Classic shell did not acknowledge config reload')


class ClassicApply:
    def __init__(self, env, run=None):
        self.env, self.run = env, run

    def _validate(self, payload):
        keys = {'config_home', 'before', 'after', 'previous_engine', 'coordinated', 'no_reload', 'baseline'}
        if not isinstance(payload, dict) or set(payload) != keys:
            raise ValueError('invalid Classic transaction')
        roots = _roots(Path(payload['config_home']), self.env)
        before, after = payload['before'], payload['after']
        if not isinstance(before, dict) or not isinstance(after, dict) or set(before) != set(after) or not before:
            raise ValueError('invalid Classic snapshots')
        if (payload['previous_engine'] not in ('classic', 'dynamic') or type(payload['coordinated']) is not bool
                or type(payload['no_reload']) is not bool or not isinstance(payload['baseline'], list)
                or not all(isinstance(item, str) for item in payload['baseline'])):
            raise ValueError('invalid Classic recovery metadata')
        for name in before:
            if not isinstance(name, str) or not _allowed(Path(name), roots):
                raise ValueError('Classic recovery path outside permitted roots')
            _decode(before[name]); _decode(after[name])
        return before, after

    def _check(self, before, after):
        for name in before:
            actual = _encode(Path(name))
            if actual not in (before[name], after[name]):
                raise ValueError(f'{name} changed since interruption; refusing to overwrite it')

    def do(self, payload):
        before, after = self._validate(payload)
        for name, old in before.items():
            if _encode(Path(name)) != old:
                raise ValueError(f'{name} changed since staging; refusing to overwrite it')
        selection = str(theme_records.selection_path(self.env))
        if selection not in after:
            raise ValueError('Classic transaction lacks a theme selection')
        def publish(name):
            path = Path(name)
            if before[name] == after[name]:
                return
            if path.is_file() and not path.is_symlink():
                configstore.backup_of(path, self.env)
            _write(path, after[name])
        for name in after:
            if name != selection:
                publish(name)
        if not payload['no_reload']:
            theme_dynamic_recovery.verify_engine('classic', self.env, self.run)
            _reload(self.env, self.run, payload['baseline'])
            theme_dynamic_recovery.verify_engine('classic', self.env, self.run)
        publish(selection)

    def verify(self, payload):
        _before, after = self._validate(payload)
        return all(_encode(Path(name)) == entry for name, entry in after.items())

    def undo(self, payload):
        before, after = self._validate(payload)
        self._check(before, after)
        selection = str(theme_records.selection_path(self.env))
        if selection not in before:
            raise ValueError('Classic transaction lacks a theme selection')
        for name, entry in reversed(list(before.items())):
            if name != selection:
                _write(Path(name), entry)
        if not payload['no_reload']:
            theme_dynamic_recovery.verify_engine('classic', self.env, self.run)
            _reload(self.env, self.run, payload['baseline'])
            if not payload['coordinated']:
                theme_dynamic_recovery.verify_engine(payload['previous_engine'], self.env, self.run)
        _write(Path(selection), before[selection])


def apply(theme_id, config_home, env, *, no_reload=False, run=None):
    """Stage and apply Classic under the caller's shared session lock."""
    from iarch.cli import theme_engine_transaction
    previous = theme_records.read_selection(env)
    if no_reload and previous['engine'] != 'classic':
        raise session_theme.SessionThemeError('cannot switch engines with --no-reload')
    if not no_reload:
        try:
            theme_dynamic_recovery.verify_engine(previous['engine'], env, run)
        except RuntimeError as exc:
            raise session_theme.SessionThemeError(f'previous shell ownership is not verified: {exc}') from exc
        baseline = compositor.config_errors(run=run)
        if baseline is None:
            raise session_theme.SessionThemeError('cannot read compositor errors before Classic apply')
    else:
        baseline = []
    pack, before, after = stage(theme_id, config_home, env)
    coordinated = previous['engine'] == 'dynamic'
    payload = {'config_home': str(config_home), 'before': before, 'after': after,
               'previous_engine': previous['engine'], 'coordinated': coordinated,
               'no_reload': no_reload, 'baseline': baseline}
    handlers = {'classic_apply': ClassicApply(env, run),
                'engine_handoff': theme_engine_transaction.EngineHandoff(env, run)}
    steps = ([('engine_handoff', {'old': 'dynamic', 'target': 'classic', 'theme_id': previous['id'],
                                  'record': theme_engine_transaction.snapshot_record(env)})]
             if coordinated else [])
    steps.append(('classic_apply', payload))
    try:
        theme_transaction.execute(steps, handlers, env=env)
    except theme_transaction.TransactionError as exc:
        raise session_theme.SessionThemeError(f'{exc}; journal: {exc.journal_path}') from exc
    if not no_reload:
        session_theme._apply_wallpaper(pack)
    print(f"theme: applied {pack['meta']['name']} ({theme_id})")
    print('reload: skipped (--no-reload)' if no_reload else 'reload: verified')
    print('audio: no playback command was run')
    return 0


def rollback(*, env=None, run=None):
    """Explicitly reverse the latest committed Classic apply, refusing stale state."""
    from iarch.cli import session_guard, theme_engine_transaction
    from iarch.lib import session_lock
    env = os.environ if env is None else env
    with session_lock.session_lock(env):
        session_guard.assert_ready(env)
        directory = theme_transaction._directory(env)
        journals = []
        for path in directory.glob('*.json'):
            record = theme_transaction._read(path)
            if record['state'] == 'committed':
                journals.append((path.stat().st_mtime_ns, path, record))
        if not journals:
            raise session_theme.SessionThemeError('no committed Classic transaction to roll back')
        _, path, record = max(journals, key=lambda item: (item[0], item[1].name))
        if not record['steps'] or record['steps'][-1]['name'] != 'classic_apply':
            raise session_theme.SessionThemeError('latest committed transaction is not a Classic apply')
        handler = ClassicApply(env, run)
        _before, after = handler._validate(record['steps'][-1]['payload'])
        selection = str(theme_records.selection_path(env))
        if selection not in after or _encode(Path(selection)) != after[selection]:
            raise session_theme.SessionThemeError('theme selection changed since apply; refusing stale rollback')
        for name, entry in after.items():
            if _encode(Path(name)) != entry:
                raise session_theme.SessionThemeError(f'{name} changed since apply; refusing stale rollback')
        handlers = {'classic_apply': handler,
                    'engine_handoff': theme_engine_transaction.EngineHandoff(env, run)}
        try:
            result = theme_transaction.revert(path.stem, handlers, env=env)
        except theme_transaction.TransactionError as exc:
            raise session_theme.SessionThemeError(f'{exc}; journal: {exc.journal_path}') from exc
        return {'id': result['id'], 'verdict': 'rolled-back'}
