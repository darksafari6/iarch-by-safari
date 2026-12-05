#!/usr/bin/env python3
# Copyright (C) 2026 Safari — GPL-3.0-or-later
"""Measure what the shell's QML actually costs to load, without a compositor.

Purpose
    Task 7 sets a budget for the shell: idle CPU under 3 percent and under 250 MB
    resident at balanced quality. Neither can be measured here, because there is
    no session and no shell process to sample. What *can* be measured offline is
    the fixed cost every session pays before it draws anything: the time to build
    the component library and its motion helpers, and the memory the engine holds
    afterwards. ``iarch-shell perf`` samples a *running* shell and reports
    "unavailable" when there is none; this tool measures the other half.

Inputs
    ``tests/qml/ComponentGallery.qml`` and a Python that can import PySide6 with a
    headless Qt platform plugin (``offscreen``). No compositor, GPU or session bus.

Outputs
    Human-readable lines, or one JSON object with ``--json``. Every number is a
    measurement taken in this process, never an estimate. Exit 0 when the library
    is inside budget, 1 when it is over budget, and — with ``--require`` — 2 when no
    measurement could be taken, so a CI gate cannot pass by not running.

What this does not measure
    Frames. No frame is rendered, no shader runs, and the cost of a layer-shell
    window on a compositor is absent. A pass here is not evidence that the 3
    percent idle-CPU budget is met; it is evidence that the budget's *floor* is
    affordable.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

#: Peak resident memory for the component library. The session budget is 250 MB
#: for the whole shell including a rendered frame; this tool holds only the loaded
#: component tree, so it is held to a smaller number that would still leave room.
LIBRARY_BUDGET_BYTES = 120 * 1024 * 1024
#: Time to instantiate every gallery instance. A shell that takes longer than this
#: to build its components will be felt as a slow login.
LIBRARY_BUDGET_MS = 400

CHILD = r'''
import json, resource, sys, time
from PySide6.QtCore import QUrl
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlEngine, QQmlComponent

started = time.monotonic()
app = QGuiApplication([])
engine = QQmlEngine()
for path in sys.argv[1].split(":"):
    if path:
        engine.addImportPath(path)
component = QQmlComponent(engine, QUrl.fromLocalFile(sys.argv[2]))
gallery = component.create()
if gallery is None:
    print(json.dumps({"error": [e.toString() for e in component.errors()][:4]}))
    sys.exit(1)
result = gallery.exercise()
elapsed = time.monotonic() - started
peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024
print(json.dumps({"result": result, "built": gallery.property("built"),
                  "load_ms": round(elapsed * 1000, 1), "peak_rss_bytes": peak}))
'''


def environment() -> dict:
    """The environment a headless Qt needs, including any local shim configured."""
    env = dict(os.environ, QT_QPA_PLATFORM='offscreen', QT_LOGGING_RULES='qt.qml.import=false')
    shim = env.get('IARCH_QML_SHIM_DIR')
    if shim:
        env['LD_LIBRARY_PATH'] = shim + (':' + env['LD_LIBRARY_PATH'] if env.get('LD_LIBRARY_PATH') else '')
    # A Qt installed outside the running interpreter's path is named here, the same
    # way tests/test_shell_qml_engine.py finds it, so both use one mechanism.
    qt_path = env.get('IARCH_QML_PYTHONPATH')
    if qt_path:
        env['PYTHONPATH'] = qt_path + (':' + env['PYTHONPATH'] if env.get('PYTHONPATH') else '')
    return env


def measure(runs: int = 3) -> dict:
    """Load the gallery ``runs`` times in fresh processes and keep the best run.

    A fresh process each time is deliberate: QML caches compiled components on
    disk, so a second load in the same process measures the cache rather than the
    work. The best of three is reported because the first load on a cold page
    cache is dominated by I/O the session does not repeat.
    """
    command = [sys.executable, '-c', CHILD, str(ROOT / 'tests/qml/stubs'),
               str(ROOT / 'tests/qml/ComponentGallery.qml')]
    samples = []
    for _ in range(max(1, runs)):
        result = subprocess.run(command, capture_output=True, text=True,
                                env=environment(), cwd=str(ROOT), timeout=180)
        line = next((row for row in result.stdout.splitlines() if row.startswith('{')), None)
        if line is None:
            return {'status': 'unavailable',
                    'reason': 'the QML engine could not load the gallery',
                    'detail': (result.stderr.strip().splitlines() or [''])[-1]}
        payload = json.loads(line)
        if payload.get('error'):
            return {'status': 'unavailable', 'reason': 'the gallery failed to build',
                    'detail': '; '.join(payload['error'])}
        samples.append(payload)
    best = min(samples, key=lambda sample: sample['load_ms'])
    failures = []
    if best['result'] != 'ok':
        failures.append(f"the gallery reported {best['result']}")
    if best['load_ms'] > LIBRARY_BUDGET_MS:
        failures.append(f"{best['load_ms']} ms to build the library exceeds {LIBRARY_BUDGET_MS} ms")
    if best['peak_rss_bytes'] > LIBRARY_BUDGET_BYTES:
        failures.append(f"{best['peak_rss_bytes'] // (1024 * 1024)} MB resident exceeds "
                        f"{LIBRARY_BUDGET_BYTES // (1024 * 1024)} MB")
    return {
        'status': 'over-budget' if failures else 'ok',
        'instances': best['built'],
        'load_ms': best['load_ms'],
        'peak_rss_bytes': best['peak_rss_bytes'],
        'runs': len(samples),
        'budget': {'load_ms': LIBRARY_BUDGET_MS, 'peak_rss_bytes': LIBRARY_BUDGET_BYTES},
        'problems': failures,
        'session_budget': {'idle_cpu_percent': 3, 'resident_bytes': 250 * 1024 * 1024},
        'session_budget_note': ('the session budget is measured by `iarch-shell perf` against a '
                                'running shell; this tool measures the library it loads'),
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--json', action='store_true', help='print one JSON object')
    parser.add_argument('--runs', type=int, default=3, help='fresh-process runs to take (default 3)')
    parser.add_argument('--require', action='store_true',
                        help='a measurement must be taken: exit non-zero rather than report unavailable')
    args = parser.parse_args(argv)
    report = measure(args.runs)
    if args.json:
        print(json.dumps(report, indent=2))
    elif report['status'] == 'unavailable':
        print(f"shell perf: unavailable: {report['reason']}: {report.get('detail', '')}", file=sys.stderr)
    else:
        print(f"shell perf: {report['instances']} component instances in {report['load_ms']} ms, "
              f"{report['peak_rss_bytes'] // (1024 * 1024)} MB resident (best of {report['runs']})")
        for problem in report['problems']:
            print(f"  over budget: {problem}", file=sys.stderr)
    if report['status'] == 'over-budget':
        return 1
    # "Unavailable" is honest for a laptop with no Qt, and fatal for a gate: a
    # budget check that did not run must not be indistinguishable from one that
    # passed. --require is what CI uses; everything else keeps the calm behaviour.
    if args.require and report['status'] == 'unavailable':
        print('shell perf: --require was given, but no measurement was taken', file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
