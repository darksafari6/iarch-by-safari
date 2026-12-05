# Copyright (C) 2026 Safari — GPL-3.0-or-later
"""Exercise QML logic with test doubles, never claim a real Quickshell session.

Purpose
    The adapters that talk to Quickshell cannot run without a compositor, so the
    logic above them is written against plain properties and driven here by
    harnesses in ``tests/qml/``. Each harness builds its doubles, calls
    ``exercise()`` and returns ``"ok"`` or a sentence saying what went wrong.

Inputs
    A Python that can import PySide6 with the ``offscreen`` platform plugin, and
    the stub modules in ``tests/qml/stubs``. The environment comes from
    ``tests/test_shell_qml_engine.engine_environment()``, which also supplies the
    sandbox linker shim when one is configured.

Outputs
    Assertions. When no engine is available the tests skip with the reason the
    shared probe returned, and that skip is counted.

Why the probe moved
    Every test here used to run its own four-line probe with ``python3`` and
    ``QSG_RHI_BACKEND=software``. That backend variable is rejected by Qt 6.5 and
    the literal ``python3`` is not the interpreter that holds PySide6 in a
    throwaway prefix, so all eight skipped with a reason that looked like a
    missing Qt. There is now one probe, in one place, and it answers for the
    interpreter that actually runs the harness.
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tests import test_shell_qml_engine as qml_engine  # noqa: E402  (the shared probe)

HARNESSES = ROOT / 'tests' / 'qml'
STUBS = HARNESSES / 'stubs'

#: The bootstrap every harness needs: an app, an engine, one component, created.
BOOTSTRAP = '''
import sys
from PySide6.QtCore import QObject, QUrl
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlEngine, QQmlComponent
app = QGuiApplication([])
engine = QQmlEngine()
for path in sys.argv[1].split(':'):
    if path:
        engine.addImportPath(path)
component = QQmlComponent(engine, QUrl.fromLocalFile(sys.argv[2]))
obj = component.create()
if obj is None:
    raise RuntimeError(str(component.errors()))
'''


def run(body: str, harness: str, *arguments: str, import_path: str = '') -> subprocess.CompletedProcess:
    """Create ``harness`` in a real engine and run ``body`` against ``obj``.

    ``body`` is the part that differs between tests. Everything above it — the
    application, the engine, the import paths, the failure when the component does
    not build — is stated once.
    """
    script = BOOTSTRAP + textwrap.dedent(body)
    return subprocess.run([sys.executable, '-c', script, import_path, str(HARNESSES / harness), *arguments],
                          capture_output=True, text=True, env=qml_engine.engine_environment(), timeout=180)


class AdapterHarnessTests(unittest.TestCase):
    """One test per harness. The name says which behaviour is being pinned."""

    def setUp(self):
        if qml_engine.ENGINE_UNAVAILABLE:
            self.skipTest(qml_engine.ENGINE_UNAVAILABLE)

    def assert_ok(self, result, *forbidden):
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        for text in ('TypeError:', 'ReferenceError:', 'Cannot assign', *forbidden):
            self.assertNotIn(text, result.stderr)

    def test_bar_navigation_validates_requests(self):
        self.assert_ok(run('''
            result = obj.exercise()
            if result != 'ok': raise RuntimeError(result)
            ''', 'BarNavigationHarness.qml'))

    def test_overview_tracks_fake_compositor(self):
        self.assert_ok(run('''
            result = obj.exercise()
            if result != 'ok': raise RuntimeError(result)
            ''', 'OverviewHarness.qml'))

    def test_surface_entrance_reduced_motion_and_none(self):
        self.assert_ok(run('''
            result = obj.exercise()
            if result != 'ok': raise RuntimeError(result)
            ''', 'SurfaceEntranceHarness.qml'))

    def test_notification_card_image_sources_and_actions(self):
        self.assert_ok(run('''
            result = obj.exercise()
            if result != 'ok': raise RuntimeError(result)
            ''', 'NotificationCardHarness.qml'))

    def test_todo_waits_for_confirmed_model_before_showing_change(self):
        """Two phases: an optimistic edit must not show until the store confirms it."""
        self.assert_ok(run('''
            for _ in range(4): app.processEvents()
            result = obj.exercise()
            if result != 'ok': raise RuntimeError(result)
            for _ in range(4): app.processEvents()
            result = obj.verify()
            if result != 'ok': raise RuntimeError(result)
            ''', 'TodoHarness.qml'))

    def test_service_controls_issue_requests_only_after_activation(self):
        """A control that is merely constructed must not have asked for anything."""
        self.assert_ok(run('''
            counts = [obj.property(n) for n in ('muteRequests', 'timerRequests', 'watchRequests')]
            if counts != [0, 0, 0]: raise RuntimeError('requests before activation: %r' % (counts,))
            for name in ('muteButton', 'timerStart', 'watchStart'):
                button = obj.findChild(QObject, name)
                if button is None: raise RuntimeError('missing ' + name)
                button.clicked.emit()
            counts = [obj.property(n) for n in ('muteRequests', 'timerRequests', 'watchRequests')]
            if counts != [1, 1, 1]: raise RuntimeError('requests after activation: %r' % (counts,))
            ''', 'ServiceControlsHarness.qml'))

    def test_completion_signal_order_does_not_duplicate_or_lose_items(self):
        """Two phases with a real event loop between them.

        The adapter restarts its capture child with ``Qt.callLater``, so the work
        is queued rather than done in line. A test that called ``verify()`` in the
        same turn would report "spectrum did not restart" for a restart that was
        about to happen -- which is what happened the first time this file ran.
        """
        self.assert_ok(run('''
            if obj.start() != 'ok': raise RuntimeError('start failed')
            for _ in range(4): app.processEvents()
            result = obj.verify()
            if result != 'ok': raise RuntimeError(result)
            ''', 'CompletionHarness.qml', import_path=str(STUBS)))

    def test_adapter_state_and_failures_with_mock_io(self):
        """Both harnesses against a bundle the real helper produced, not a fixture."""
        with tempfile.TemporaryDirectory() as temporary:
            environment = dict(qml_engine.engine_environment(),
                               HOME=temporary, IARCH_CONFIG_DIR=str(Path(temporary) / 'config'))
            projection = subprocess.run([sys.executable, str(ROOT / 'iarch' / 'cli' / 'shell_projection.py'),
                                         '--reference-preview'],
                                        capture_output=True, text=True, env=environment, timeout=120)
            self.assertEqual(projection.returncode, 0, projection.stderr)
            result = run('''
                result = obj.exercise(sys.argv[3])
                if result != 'ok': raise RuntimeError(result)
                ''', 'AdapterHarness.qml', projection.stdout, import_path=str(STUBS))
            self.assert_ok(result)

    def test_core_harness_stops_at_the_layer_shell_window(self):
        """The one harness that cannot run here, and the exact reason it cannot.

        ``CoreHarness`` builds ``ShellCore``, which builds ``SurfaceHost``, which
        builds ``SurfaceWindow`` -- and ``SurfaceWindow`` needs ``WlrLayershell``,
        an attached object only a compositor can supply. A pure-QML double cannot
        fake an attached property, so this is a boundary rather than a bug. Naming
        the failing file and the failing line keeps it a known limit: if one of
        those three files changes, this test fails and someone re-reads the claim
        instead of inheriting it.
        """
        with tempfile.TemporaryDirectory() as temporary:
            environment = dict(qml_engine.engine_environment(),
                               HOME=temporary, IARCH_CONFIG_DIR=str(Path(temporary) / 'config'))
            projection = subprocess.run([sys.executable, str(ROOT / 'iarch' / 'cli' / 'shell_projection.py'),
                                         '--reference-preview'],
                                        capture_output=True, text=True, env=environment, timeout=120)
            self.assertEqual(projection.returncode, 0, projection.stderr)
            result = run('''
                result = obj.exercise(sys.argv[3])
                if result != 'ok': raise RuntimeError(result)
                ''', 'CoreHarness.qml', projection.stdout, import_path=str(STUBS))
        output = result.stdout + result.stderr
        self.assertNotEqual(0, result.returncode, output)
        self.assertIn('SurfaceWindow.qml:29:5: Non-existent attached object', output)
        self.assertIn('WlrLayershell', (ROOT / 'iarch' / 'shell' / 'services' / 'SurfaceWindow.qml').read_text())


if __name__ == '__main__':
    unittest.main()
