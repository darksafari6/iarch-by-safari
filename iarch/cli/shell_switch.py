#!/usr/bin/env python3
# Copyright (C) 2026 Safari — GPL-3.0-or-later
"""shell_switch — the sequence that runs one shell engine and never two.

Purpose
    D-T1-01 in docs/DECISIONS.md says exactly one engine runs. This module is the
    order the steps happen in, and the rollback that keeps that promise true when a
    step fails: snapshot, stop the engine that has to give way, start the one that
    was asked for, prove it is up inside the budget, and put the session back the
    way it was if any of that fails. It renders no theme and edits no configuration
    file; the records it writes are the two ``iarch.cli.engine_state`` owns.

Inputs
    A target engine id, an environment mapping, and injectable ``run``, ``spawn``,
    ``clock`` and ``sleep``, so the whole sequence is testable without a compositor,
    a shell or a wall clock.

Outputs
    A report dict — what was running before, every step with its own verdict, the
    rollback when there was one, and a verdict of ``switched``, ``already``,
    ``dry-run`` or ``rolled-back``. ``RefusedError`` carries both the sentence a
    person reads and the report of what was undone; ``SwitchError`` is a usage or
    data problem that changed nothing.

Dependencies
    ``iarch.cli.theme_engine`` (catalogue), ``iarch.cli.engine_state`` (records and
    probes), ``iarch.cli.engine_steps`` (stop, start, prove), ``iarch.lib.processes``
    (terminating a half-started engine), ``iarch.lib.runner`` (the default runner).
"""
from __future__ import annotations

import time
from pathlib import Path
from typing import Any, Callable, Dict, Mapping, Optional

from iarch.cli import engine_state, engine_steps, theme_engine as engines
from iarch.lib import processes, runner, session_lock

#: The rollback contract: stop, start and prove all finish inside this, or the
#: session goes back. Ten seconds is also the window Quickshell's own crash handler
#: uses before it refuses to restart a shell, so an engine that cannot come up in
#: ten seconds is one its own toolkit would not retry either (src/launch/main.cpp).
BUDGET_SECONDS = engines.SWITCH_BUDGET_SECONDS

Spawner = engine_steps.Spawner


class SwitchError(RuntimeError):
    """A usage or data problem: an unknown engine, an unreadable snapshot."""


class RefusedError(RuntimeError):
    """The switch did not complete, and the session was put back as it was.

    ``report`` carries the steps that did run, so a caller can show what was
    stopped, what was started and what the rollback did — not only why.
    """

    def __init__(self, message: str, report: Optional[Mapping[str, Any]] = None) -> None:
        super().__init__(message)
        self.report: Optional[Mapping[str, Any]] = report


def switch(target_id: str, env: Optional[Mapping[str, str]] = None, *,
           run: Optional[runner.Runner] = None, spawn: Optional[Spawner] = None,
           clock: Optional[Callable[[], float]] = None,
           sleep: Optional[Callable[[float], None]] = None, budget: float = BUDGET_SECONDS,
           grace: float = engine_steps.STOP_GRACE_SECONDS,
           dry_run: bool = False) -> Dict[str, Any]:
    """Switch through the same verified notification handoff as the CLI.

    ``grace`` remains accepted for source compatibility; handoff process control
    uses its own bounded stop grace. Dry runs do not mutate the session.
    """
    if dry_run:
        return _switch_locked(target_id, env, run=run, spawn=spawn, clock=clock,
                              sleep=sleep, budget=budget, grace=grace, dry_run=True)
    return verified_switch(target_id, env, run=run, spawn=spawn, clock=clock,
                           sleep=sleep, budget=budget)


def _switch_locked(target_id: str, env: Optional[Mapping[str, str]] = None, *,
           run: Optional[runner.Runner] = None, spawn: Optional[Spawner] = None,
           clock: Optional[Callable[[], float]] = None,
           sleep: Optional[Callable[[float], None]] = None, budget: float = BUDGET_SECONDS,
           grace: float = engine_steps.STOP_GRACE_SECONDS,
           dry_run: bool = False) -> Dict[str, Any]:
    """Switch the running engine, or refuse and leave the session as it was."""
    clock = clock or time.monotonic
    sleep = sleep or time.sleep
    target = engines.engine(target_id)
    if target is None:
        raise SwitchError(f"unknown engine '{target_id}'; the engines are "
                          + ", ".join(f"{key} ({value})"
                                      for key, value in sorted(engines.engine_names().items())))
    before = engine_state.state(env, run=run)
    report: Dict[str, Any] = {
        "command": "to", "target": target.id, "target_name": target.name,
        "dry_run": dry_run, "budget_seconds": budget, "before": before, "steps": [],
        "rollback": None, "verdict": "dry-run" if dry_run else "refused",
        "record_path": str(engines.engine_record_path(env)),
    }
    unsearched = [key for key, scan in before["engines"].items() if not scan.get("searched")]
    if unsearched:
        raise RefusedError("cannot inspect every shell engine (" + ", ".join(unsearched)
                           + "); no changes made", report)
    alive = engine_state.running_ids(before)
    if len(alive) > 1:
        # Two engines running is the state this command exists to end, but guessing
        # which one to kill would guess which one the person wants to keep.
        raise RefusedError("more than one shell engine is running (" + ", ".join(alive)
                           + "), so there is no single previous engine to restore. Stop one of "
                             "them, then run this command again.", report)
    previous = engines.engine(alive[0]) if alive else (
        engines.engine(before["record"]["engine"]) or engines.default_engine())
    previous_pids = before["engines"].get(previous.id, {}).get("pids", [])

    if alive == [target.id]:
        report["verdict"] = "already"
        report["steps"].append({"step": "already-running", "engine": target.id,
                                "pids": previous_pids,
                                "record_agreed": before["record"]["engine"] == target.id})
        if before["record"]["engine"] != target.id and not dry_run:
            engine_state.write_engine_record(target.id, before["record"]["engine"], env=env)
            report["steps"].append({"step": "record", "engine": target.id,
                                    "note": "the record named another engine and was corrected"})
        return report

    # 0. Preflight, before anything is stopped: an engine whose binary is missing,
    #    or whose QML entry point was never installed, cannot come up, and finding
    #    that out after stopping a working shell is how a session ends up with none.
    missing = _preflight(target, env)
    if missing:
        report["verdict"] = "refused"
        report["steps"].append({"step": "preflight", "engine": target.id, "missing": missing})
        raise RefusedError(f"{target.name} cannot run: {missing}. Nothing was stopped and the "
                           f"session is still running {previous.name}.", report)

    # This point-in-time preflight is not proof of future ownership/handoff.
    owner = before["notification"]
    if not owner.get("searched"):
        raise RefusedError("cannot inspect notification ownership; no changes made", report)
    if owner.get("unique_name") and owner.get("pid") not in previous_pids:
        raise RefusedError("notification server is owned by another or unknown process; "
                           "no changes made", report)

    if dry_run:
        report["steps"] = [
            {"step": "stop", "engine": previous.id, "pids": previous_pids,
             "command": list(previous.stop_command) if previous.stop_command else None,
             "by_signal": previous.stops_by_signal},
            {"step": "start", "engine": target.id, "command": list(target.start_command)},
            {"step": "verify", "within_seconds": budget},
        ]
        return report

    started = clock()
    deadline = started + max(0.0, budget)
    # 1. Snapshot before anything is touched: this is what `rollback` restores.
    report["steps"].append({
        "step": "snapshot",
        "path": str(engine_state.write_switch_snapshot(previous.id, previous_pids,
                                                       before["record"], budget, env))})

    # 2. Stop the engine that has to give way. Nothing is started until it is gone.
    stop = engine_steps.stop(previous, previous_pids, run=run, grace=grace, clock=clock,
                             sleep=sleep)
    report["steps"].append(dict(stop, step="stop"))
    remaining = engines.running(previous, run=run)
    if not stop["stopped"] or not remaining.searched or remaining.running:
        raise RefusedError(f"{previous.name} could not be stopped or its exit could not be "
                           f"verified, so {target.name} was not started: "
                           + str(stop.get("note") or remaining.note or "process still running"), report)

    # 3. Start the engine that was asked for.
    start = engine_steps.start(target, spawn=spawn)
    report["steps"].append(dict(start, step="start"))
    if not start["started"]:
        _undo(previous, target, start, start["note"], env, run, spawn, clock, sleep,
              deadline, report)
        recovery = "the target was stopped and the previous engine started again" if report["rollback"]["previous_is_up"] else (
            "recovery was incomplete; inspect the rollback report and restore the shell manually")
        raise RefusedError(f"{target.name} could not be started ({start['note']}); {recovery}", report)

    # 4. Prove it is up inside the budget, or put the session back.
    verify = engine_steps.is_up(target, run=run, deadline=deadline, clock=clock, sleep=sleep)
    report["steps"].append(dict(verify, step="verify"))
    if not verify["up"]:
        reason = verify.get("note") or f"proved only as {verify.get('how')}"
        _undo(previous, target, start, reason, env, run, spawn, clock, sleep, deadline, report)
        recovery = "the target was stopped and the previous engine started again" if report["rollback"]["previous_is_up"] else (
            "recovery was incomplete; inspect the rollback report and restore the shell manually")
        raise RefusedError(f"{target.name} was not up within {budget:g} seconds ({reason}); "
                           f"{recovery}", report)

    # 5. It is up, so the choice is recorded and the snapshot stays for `rollback`.
    engine_state.write_engine_record(target.id, previous.id, env=env)
    report["verdict"] = "switched"
    report["after"] = engine_state.state(env, run=run)
    report["steps"].append({"step": "record", "engine": target.id,
                            "path": report["record_path"]})
    return report


def verified_switch(target_id, env=None, *, run=None, spawn=None, clock=None, sleep=None,
                    budget=BUDGET_SECONDS, dry_run=False, coordinated=False):
    """Switch via journalled notification handoff; refuse without proof of ownership."""
    from iarch.cli import shell_handoff
    clock, sleep = clock or time.monotonic, sleep or time.sleep
    if dry_run:
        return _switch_locked(target_id, env, run=run, spawn=spawn, clock=clock,
                              sleep=sleep, budget=budget, dry_run=True)
    with session_lock.session_lock(env):
        from iarch.cli import session_guard
        session_guard.assert_ready(env)
        report = _switch_locked(target_id, env, run=run, spawn=spawn, clock=clock,
                                sleep=sleep, budget=budget, dry_run=True)
        report['dry_run'] = False
        # Standalone starts must have a selected, valid Dynamic pack before
        # stopping the working shell. Coordinated apply publishes its selection
        # only after its separate theme IPC acknowledgement succeeds.
        if target_id == engines.ENGINE_DYNAMIC and not coordinated:
            from iarch.cli import shell_projection
            try:
                bundle = shell_projection.build(env=env)
                if not bundle['surfaces']['bar']['enabled']:
                    raise ValueError('the selected Dynamic theme has no enabled startup bar')
            except (ValueError, OSError, ImportError) as exc:
                report['verdict'] = 'refused'
                raise RefusedError(f'no valid selected Dynamic theme: {exc}; nothing was stopped', report) from exc
        if report['verdict'] == 'already':
            before = report['before']
            pids = before['engines'][target_id]['pids']
            owner = before['notification']
            if (len(pids) != 1 or not owner.get('searched') or not owner.get('unique_name')
                    or owner.get('pid') not in pids):
                raise RefusedError('cannot verify the running engine owns notifications', report)
            if target_id == engines.ENGINE_DYNAMIC and not coordinated:
                control = shell_handoff.ProcessControl(run=run, env=env)
                if not control.ready(target_id):
                    raise RefusedError('running Dynamic shell has no ready theme', report)
            if before['record']['engine'] != target_id:
                engine_state.write_engine_record(target_id, before['record']['engine'], env=env)
                report['steps'].append({'step': 'record', 'engine': target_id,
                                        'path': report['record_path']})
            return report
        alive = engine_state.running_ids(report['before'])
        if len(alive) != 1:
            raise RefusedError('cannot hand off without exactly one running engine', report)
        control = shell_handoff.ProcessControl(run=run, spawn=spawn, clock=clock, sleep=sleep, env=env,
                                               require_theme=not coordinated)
        probe = shell_handoff.NameOwnerProbe(run=run)
        try:
            state = shell_handoff.handoff(alive[0], target_id, env=env, probe=probe,
                                          control=control, clock=clock, sleep=sleep,
                                          claim_seconds=min(budget, shell_handoff.CLAIM_SECONDS))
        except shell_handoff.HandoffError as exc:
            state = exc.state
            restored = state.get('phase') == 'FAILED_SAFE'
            report['verdict'] = 'rolled-back' if restored else 'rollback-incomplete'
            report['handoff'] = state
            report['steps'] = [{'step': 'handoff', 'phase': phase} for phase in state.get('history', [])]
            report['rollback'] = {'previous_is_up': restored,
                                  'record_restored': alive[0] if restored else None,
                                  'reason': str(exc)}
            raise RefusedError(f'notification handoff failed: {exc}', report) from exc
        report['handoff'] = state
        report['steps'] = [{'step': 'handoff', 'engine': target_id, 'phase': phase}
                           for phase in state.get('history', [])]
        report['verdict'] = 'switched'
        report['after'] = engine_state.state(env, run=run)
        return report


def _preflight(record: engines.Engine, env: Optional[Mapping[str, str]]) -> Optional[str]:
    """Why an engine could not run, or ``None`` when nothing is missing."""
    if runner.which(record.binary) is None:
        return f"`{record.binary}` is not installed"
    try:
        entry = engines.shell_entry(record.id, env)
    except ValueError as exc:
        return str(exc)
    if entry is not None and not Path(entry).is_file():
        return (f"its entry point {entry} does not exist, so the engine has nothing to load "
                "(the installer puts it there)")
    if entry is not None:
        try:
            if 'IARCH_SHELL_SKELETON_NOT_READY' in Path(entry).read_text(encoding='utf-8'):
                return 'the installed dynamic shell is only a skeleton and is not ready to run'
        except (OSError, UnicodeError):
            return f'cannot read shell entry point {entry}'
    if record.id == engines.ENGINE_DYNAMIC and not engine_state.dynamic_engine_enabled(env):
        return 'dynamic_engine_enabled is false; explicit opt-in is required'
    return None


def _undo(previous: engines.Engine, target: engines.Engine, start: Mapping[str, Any],
          reason: Optional[str], env: Optional[Mapping[str, str]],
          run: Optional[runner.Runner], spawn: Optional[Spawner],
          clock: Callable[[], float], sleep: Callable[[float], None], deadline: float,
          report: Dict[str, Any]) -> None:
    """Stop the half-started engine, bring the previous one back, restore the record."""
    launch = spawn or processes.spawn
    undo: Dict[str, Any] = {"reason": reason, "steps": []}
    if start.get("pid"):
        stopped = processes.terminate([int(start["pid"])], clock=clock, sleep=sleep)
        undo["steps"].append({"step": "stop-half-started", "engine": target.id,
                              "exited": stopped["exited"], "killed": stopped["killed"],
                              "survivors": stopped.get("survivors", [])})
    stray = engines.running(target, run=run)
    if stray.running:
        stopped = processes.terminate(stray.pids, clock=clock, sleep=sleep)
        undo["steps"].append({"step": "stop-target", "engine": target.id,
                              "survivors": stopped.get("survivors", [])})
    # Never start the previous engine while the attempted target may still run.
    # A failed process-table query is not evidence that it exited.
    remaining = engines.running(target, run=run)
    if not remaining.searched or remaining.running:
        undo["previous_is_up"] = False
        undo["record_restored"] = None
        undo["note"] = "could not prove the target stopped; previous engine was not restarted"
        report["rollback"] = undo
        report["verdict"] = "rollback-incomplete"
        return
    restarted = engine_steps.start(previous, spawn=launch)
    undo["steps"].append(dict(restarted, step="restart-previous"))
    if restarted["started"]:
        # The budget for coming back is whatever is left of the switch budget, and
        # never less than the grace a stopped process is given: a rollback that
        # gives up sooner than the switch did would report a failure it caused.
        back = engine_steps.is_up(previous, run=run,
                                  deadline=max(deadline, clock() + engine_steps.STOP_GRACE_SECONDS),
                                  clock=clock, sleep=sleep)
        undo["steps"].append(dict(back, step="verify-previous"))
        undo["previous_is_up"] = back["up"]
    else:
        undo["previous_is_up"] = False
        undo["note"] = (f"{previous.name} could not be started again, so the session has no "
                        "shell until one is started by hand")
    undo["record_restored"] = previous.id
    engine_state.write_engine_record(previous.id, engine_state.engine_record(env).get("previous"),
                                     env=env)
    report["rollback"] = undo
    report["verdict"] = "rolled-back"


def rollback(env: Optional[Mapping[str, str]] = None, *,
             run: Optional[runner.Runner] = None, spawn: Optional[Spawner] = None,
             clock: Optional[Callable[[], float]] = None,
             sleep: Optional[Callable[[float], None]] = None,
             budget: float = BUDGET_SECONDS) -> Dict[str, Any]:
    """Restore the previous engine through a verified reverse handoff."""
    with session_lock.session_lock(env):
        from iarch.cli import session_guard
        session_guard.assert_ready(env)
        snapshot = engine_state.switch_record(env)
        if not snapshot or snapshot.get('schema_version') not in (1, 2):
            raise SwitchError(f'no switch to roll back: {engines.switch_record_path(env)}')
        if snapshot.get('schema_version') == 2 and snapshot.get('phase') != 'VERIFIED':
            raise SwitchError('handoff is not in VERIFIED state; use recover')
        previous = snapshot.get('previous_engine')
        if engines.engine(previous) is None:
            raise SwitchError(f'the snapshot names an engine this build does not know: {previous!r}')
        report = verified_switch(previous, env, run=run, spawn=spawn, clock=clock, sleep=sleep, budget=budget)
        report['verdict'] = 'rolled-back'
        return report


def _rollback_locked(env: Optional[Mapping[str, str]] = None, *,
             run: Optional[runner.Runner] = None, spawn: Optional[Spawner] = None,
             clock: Optional[Callable[[], float]] = None,
             sleep: Optional[Callable[[float], None]] = None,
             budget: float = BUDGET_SECONDS) -> Dict[str, Any]:
    """Restore the engine the last switch snapshotted, and stop the other one."""
    clock = clock or time.monotonic
    sleep = sleep or time.sleep
    snapshot = engine_state.switch_record(env)
    if not snapshot:
        raise SwitchError(f"there is no switch to roll back: {engines.switch_record_path(env)} "
                          "is absent or unreadable")
    previous = engines.engine(str(snapshot.get("previous_engine") or ""))
    if previous is None:
        raise SwitchError("the switch snapshot names an engine this build does not know: "
                          f"{snapshot.get('previous_engine')!r}")
    report: Dict[str, Any] = {"command": "rollback", "target": previous.id,
                              "target_name": previous.name, "steps": [], "verdict": "refused",
                              "snapshot": snapshot,
                              "record_path": str(engines.engine_record_path(env))}
    scan = engines.running(previous, run=run)
    if not scan.searched:
        raise RefusedError("cannot inspect the previous engine; no changes made", report)
    if not scan.running:
        missing = _preflight(previous, env)
        if missing:
            raise RefusedError(f"cannot restore {previous.name}: {missing}; no changes made", report)
    for other in engines.ENGINES:
        if other.id == previous.id:
            continue
        stray = engines.running(other, run=run)
        if not stray.searched:
            raise RefusedError(f"cannot inspect {other.name}; previous engine was not started", report)
        if stray.running:
            stopped = processes.terminate(stray.pids, clock=clock, sleep=sleep)
            report["steps"].append({"step": "stop-other", "engine": other.id,
                                    "survivors": stopped.get("survivors", []),
                                    "refused": stopped.get("refused", [])})
            remaining = engines.running(other, run=run)
            if stopped.get("refused") or not remaining.searched or remaining.running:
                raise RefusedError(f"could not prove {other.name} stopped; "
                                   "previous engine was not started", report)
    if scan.running:
        report["steps"].append({"step": "already-running", "pids": list(scan.pids)})
    else:
        started = engine_steps.start(previous, spawn=spawn)
        report["steps"].append(dict(started, step="restart-previous"))
        if not started["started"]:
            raise RefusedError(f"{previous.name} could not be started ({started['note']})", report)
        verify = engine_steps.is_up(previous, run=run, deadline=clock() + max(0.0, budget),
                                    clock=clock, sleep=sleep)
        report["steps"].append(dict(verify, step="verify"))
        if not verify["up"]:
            raise RefusedError(f"{previous.name} did not come up within {budget:g} seconds "
                               f"({verify.get('note')})", report)
    engine_state.write_engine_record(previous.id, None, env=env)
    report["verdict"] = "rolled-back"
    report["after"] = engine_state.state(env, run=run)
    return report
