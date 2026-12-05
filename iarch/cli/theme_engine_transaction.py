# Copyright (C) 2026 Safari — GPL-3.0-or-later
"""Journal step for a verified, reversible shell-engine handoff.

Inputs: old and target engine identifiers and injectable process/bus controls.
Outputs: one verified engine or an error leaving the journal recoverable.
"""
import base64
import json

from iarch.cli import engine_state, shell_handoff, shell_switch, theme_dynamic_recovery, theme_engine


def snapshot_record(env):
    path = theme_engine.engine_record_path(env)
    if path.is_symlink() or (path.exists() and not path.is_file()):
        raise OSError('unsafe engine state record')
    if not path.exists():
        return {'data': None, 'mode': None}
    data = path.read_bytes()
    return {'data': base64.b64encode(data).decode(), 'mode': path.stat().st_mode & 0o7777}


class EngineHandoff:
    def __init__(self, env, run=None, spawn=None, clock=None, sleep=None):
        self.env, self.run, self.spawn = env, run, spawn
        self.clock, self.sleep = clock, sleep

    def _validate(self, payload):
        if (not isinstance(payload, dict) or set(payload) - {'old', 'target', 'theme_id', 'record'}
                or not {'old', 'target'}.issubset(payload)
                or {payload['old'], payload['target']} != {'classic', 'dynamic'}
                or ('theme_id' in payload and (payload['old'] != 'dynamic'
                    or not isinstance(payload['theme_id'], str) or not payload['theme_id']))):
            raise ValueError('invalid engine handoff transaction')
        if 'record' in payload:
            record = payload['record']
            if (not isinstance(record, dict) or set(record) != {'data', 'mode'}
                    or (record['data'] is None and record['mode'] is not None)
                    or (record['data'] is not None and (not isinstance(record['data'], str)
                        or type(record['mode']) is not int or not 0 <= record['mode'] <= 0o7777))):
                raise ValueError('invalid engine state snapshot')
            if record['data'] is not None:
                base64.b64decode(record['data'], validate=True)

    def _switch(self, target):
        return shell_switch.verified_switch(target, env=self.env, run=self.run,
                                            spawn=self.spawn, clock=self.clock, sleep=self.sleep,
                                            coordinated=True)

    def _check_record(self, payload):
        if 'record' not in payload:
            return
        current = snapshot_record(self.env)
        if current == payload['record']:
            return
        if current['data'] is None:
            raise ValueError('engine record disappeared during transaction')
        try:
            value = json.loads(base64.b64decode(current['data'], validate=True))
        except (ValueError, UnicodeError) as exc:
            raise ValueError('engine record changed during transaction') from exc
        if (not isinstance(value, dict) or set(value) != {'schema_version', 'engine', 'previous', 'switched_at'}
                or value['schema_version'] != 1 or value['engine'] not in (payload['old'], payload['target'])
                or value['previous'] not in (None, payload['old'], payload['target'])):
            raise ValueError('engine record changed during transaction')

    def do(self, payload):
        self._validate(payload)
        self._check_record(payload)
        theme_dynamic_recovery.verify_engine(payload['old'], self.env, self.run)
        self._switch(payload['target'])

    def verify(self, payload):
        self._validate(payload)
        theme_dynamic_recovery.verify_engine(payload['target'], self.env, self.run)
        return True

    def undo(self, payload):
        self._validate(payload)
        self._check_record(payload)
        journal = engine_state.switch_record(self.env)
        if journal and journal.get('schema_version') == 2 and journal.get('phase') not in shell_handoff.TERMINAL:
            if {journal.get('previous_engine'), journal.get('target_engine')} != {payload['old'], payload['target']}:
                raise RuntimeError('unfinished handoff does not match this transaction')
            control = shell_handoff.ProcessControl(run=self.run, spawn=self.spawn, env=self.env,
                                                   clock=self.clock, sleep=self.sleep)
            probe = shell_handoff.NameOwnerProbe(run=self.run)
            shell_handoff.recover(env=self.env, probe=probe, control=control,
                                  clock=self.clock, sleep=self.sleep)
        self._switch(payload['old'])
        theme_dynamic_recovery.verify_engine(payload['old'], self.env, self.run)
        if 'theme_id' in payload:
            from iarch.cli import theme_pack_apply
            if not theme_pack_apply._signal(payload['theme_id'], self.run):
                raise RuntimeError('previous Dynamic theme could not be restored')
        if 'record' in payload:
            self._check_record(payload)
            record = payload['record']
            snapshot = (('missing', None, None) if record['data'] is None else
                        ('file', base64.b64decode(record['data'], validate=True), None))
            theme_dynamic_recovery.restore_entry(theme_engine.engine_record_path(self.env), snapshot, record['mode'])
