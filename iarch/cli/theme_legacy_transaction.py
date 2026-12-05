# Copyright (C) 2026 Safari — GPL-3.0-or-later
"""Stage legacy glass-preset outputs for the shared Classic file journal.

Inputs: the existing preset CLI arguments and user environment. Outputs: the
same generated files and settings, with durable guarded file recovery.
"""
import contextlib
import copy
import io
import sys
import tempfile
from pathlib import Path

from iarch.cli import (session_theme, theme, theme_classic_transaction,
                       theme_dynamic_recovery, theme_records)
from iarch.lib import compositor, configstore, theme_transaction


def apply(args, env):
    config_home = theme._config_home(args.config_home)
    roots = theme_classic_transaction._roots(config_home, env)
    configstore.load('settings', theme.ROOT, env)
    tokens, preset, _colour, intensity = theme._resolve(args.preset, args.intensity, env)
    reduced, _source = theme._resolve_reduce_motion(args.reduce_motion, env)
    targets = theme._plan(tokens, preset, intensity, config_home, reduce_motion=reduced)
    config = configstore.config_dir(env)
    paths = list(dict.fromkeys([Path(path) for path, _body, _rendered in targets] +
                              [configstore.user_path('settings', env), theme_records.selection_path(env)]))
    if any(not theme_classic_transaction._allowed(path, roots) for path in paths):
        raise theme.ThemeError('legacy Classic output escapes its configuration roots')
    before = {str(path): theme_classic_transaction._encode(path) for path in paths}
    with tempfile.TemporaryDirectory(prefix='iarch-glass-stage-') as temporary:
        home = Path(temporary) / 'home'
        stage_config = home / 'config'
        stage_user = (stage_config / config.relative_to(config_home)
                      if config == config_home or config.is_relative_to(config_home)
                      else home / 'user-config')
        mappings = sorted([(config_home, stage_config), (config, stage_user)],
                          key=lambda pair: len(pair[0].parts), reverse=True)
        stage_env = dict(env, HOME=str(home), IARCH_CONFIG_DIR=str(stage_user),
                         IARCH_STATE_DIR=str(home / 'state'))
        for path in paths:
            theme_classic_transaction._write(theme_classic_transaction._map_path(path, mappings), before[str(path)])
        staged_args = copy.copy(args)
        staged_args.config_home = str(stage_config)
        staged_args.no_reload = True
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            result = theme._cmd_apply_locked(staged_args, stage_env)
        if result != theme.EXIT_OK:
            return result
        after = {}
        for path in paths:
            entry = theme_classic_transaction._encode(theme_classic_transaction._map_path(path, mappings))
            if entry['kind'] == 'symlink':
                entry['link'] = theme_classic_transaction._unmap_link(entry['link'], mappings)
            after[str(path)] = entry
        out, err = stdout.getvalue(), stderr.getvalue()
        for source, staged in mappings:
            out = out.replace(str(staged), str(source))
            err = err.replace(str(staged), str(source))
    # In an actual Hyprland session, verify before committing and compensate on
    # any reload/config-error failure. Outside a session preserve the historical
    # best-effort reload, which is useful for offline configuration preparation.
    live = bool(env.get('HYPRLAND_INSTANCE_SIGNATURE')) and not args.no_reload
    baseline = []
    if live:
        try:
            theme_dynamic_recovery.verify_engine('classic', env, None)
        except RuntimeError as exc:
            raise theme.ThemeError(f'previous shell ownership is not verified: {exc}') from exc
        baseline = compositor.config_errors()
        if baseline is None:
            raise theme.ThemeError('cannot read compositor errors before Classic apply')
    payload = {'config_home': str(config_home), 'before': before, 'after': after,
               'previous_engine': 'classic', 'coordinated': False, 'no_reload': not live, 'baseline': baseline}
    handler = theme_classic_transaction.ClassicApply(env)
    try:
        theme_transaction.execute([('classic_apply', payload)], {'classic_apply': handler}, env=env)
    except theme_transaction.TransactionError as exc:
        raise theme.ThemeError(f'{exc}; journal: {exc.journal_path}') from exc
    if not args.no_reload:
        out = out.replace('reload: skipped (--no-reload)\n', '')
    print(out, end='')
    print(err, end='', file=sys.stderr)
    if live:
        theme._say('reload: verified')
    elif not args.no_reload:
        theme._reload(env, dry_run=False, no_reload=False)
    return result
