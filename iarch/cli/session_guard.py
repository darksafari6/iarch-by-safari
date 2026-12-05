# Copyright (C) 2026 Safari — GPL-3.0-or-later
"""Refuse session mutations while a previous operation needs recovery.

Inputs: an iArch environment. Outputs: no value, or a SessionBlocked error
with the journal that must be resolved. Callers hold the shared session lock.
"""
from iarch.cli import engine_state, shell_handoff, theme_engine
from iarch.lib import theme_transaction


class SessionBlocked(OSError):
    """A session mutation was refused before changing anything."""


def assert_ready(env=None):
    """Check both journal families without repairing or overwriting them."""
    try:
        theme_transaction.assert_finished(env)
    except theme_transaction.TransactionError as exc:
        location = f' ({exc.journal_path})' if exc.journal_path else ''
        raise SessionBlocked(f'{exc}{location}; inspect the journal before continuing') from exc
    path = theme_engine.switch_record_path(env)
    if not path.exists() and not path.is_symlink():
        return
    if (path.is_symlink() or not path.is_file()
            or path.stat().st_size > theme_transaction.MAX_JOURNAL_BYTES):
        raise SessionBlocked(f'unsafe shell handoff journal {path}; inspect it before continuing')
    state = engine_state.switch_record(env)
    if (not state or type(state.get('schema_version')) is not int
            or state['schema_version'] not in (1, 2)):
        raise SessionBlocked(f'unreadable shell handoff journal {path}; inspect it before continuing')
    if state['schema_version'] == 2 and state.get('phase') not in shell_handoff.TERMINAL:
        raise SessionBlocked('unfinished shell handoff; run iarch-shell-switch recover')
