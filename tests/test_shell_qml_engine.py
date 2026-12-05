# Copyright (C) 2026 Safari — GPL-3.0-or-later
"""Load the shell in a real QML engine, offscreen, with no compositor.

Purpose
    Every other shell test reads QML as text, or evaluates a pure-JS helper with
    Node. Neither can catch a wrong property, an assignment to a read-only one, a
    missing attached object or a type that fails to resolve — the failures that
    actually stop a shell from starting. This module creates the components, the
    runtime and the theme-swap path in a genuine Qt QML engine under
    ``QT_QPA_PLATFORM=offscreen`` and asserts what they do.

Inputs
    ``iarch/shell/components/``, ``iarch/shell/components/motion/``,
    ``iarch/shell/runtime/``, the harnesses in ``tests/qml/`` and the synthetic
    Quickshell doubles in ``tests/qml/stubs/``. Nothing touches a session bus, a
    compositor or a real home directory.

Outputs
    One test class per layer, each skipped with a stated reason when the engine is
    genuinely unavailable. A skip here is not a pass: the previous report listed
    these as "offscreen execution skipped" because Qt could not be installed, and
    this module turns that into a real result wherever Qt is present.

What a pass does and does not mean
    A component that builds in an offscreen engine has resolved every type,
    property and binding it declares. It has not been *rendered*: shaders, masks,
    blur and layer-shell geometry need a GPU and a compositor, and those remain
    ``UNTESTED-LIVE`` (ENG-16).
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STUBS = ROOT / 'tests' / 'qml' / 'stubs'
HARNESSES = ROOT / 'tests' / 'qml'
PROJECTION_HELPER = ROOT / 'iarch' / 'cli' / 'shell_projection.py'

DRIVER = textwrap.dedent('''
    import json, sys
    from PySide6.QtCore import QUrl
    from PySide6.QtGui import QGuiApplication
    from PySide6.QtQml import QQmlEngine, QQmlComponent
    app = QGuiApplication([])
    engine = QQmlEngine()
    for path in sys.argv[1].split(":"):
        if path:
            engine.addImportPath(path)
    component = QQmlComponent(engine, QUrl.fromLocalFile(sys.argv[2]))
    payload = {"status": str(component.status()),
               "errors": [f"{e.line()}: {e.toString()}" for e in component.errors()][:6]}
    obj = component.create()
    payload["created"] = obj is not None
    if obj is not None and len(sys.argv) > 3 and sys.argv[3]:
        arguments = sys.argv[4:]
        try:
            payload["result"] = getattr(obj, sys.argv[3])(*arguments)
        except Exception as exc:
            payload["call_error"] = f"{type(exc).__name__}: {exc}"
    if obj is not None:
        for name in ("built",):
            try:
                payload[name] = obj.property(name)
            except Exception:
                pass
    print(json.dumps(payload))
''')


def engine_environment() -> dict:
    """A Qt that can start offscreen, plus any local shim the environment needs.

    Some sandboxes have the Qt wheels but not the distribution graphics libraries
    they link against. If ``IARCH_QML_SHIM_DIR`` names a directory of stubs, it is
    put on the loader path; that is a sandbox accommodation, never something the
    repository needs on a real machine.
    """
    environment = dict(os.environ, QT_QPA_PLATFORM='offscreen', QT_LOGGING_RULES='qt.qml.import=false')
    shim = os.environ.get('IARCH_QML_SHIM_DIR')
    if shim:
        environment['LD_LIBRARY_PATH'] = shim + (':' + environment['LD_LIBRARY_PATH']
                                                 if environment.get('LD_LIBRARY_PATH') else '')
    qt_path = os.environ.get('IARCH_QML_PYTHONPATH')
    if qt_path:
        environment['PYTHONPATH'] = qt_path
    return environment


def probe_engine() -> str:
    """Empty string when a real QML engine works here, else the reason it does not."""
    if shutil.which(sys.executable) is None:
        return 'no python interpreter'
    probe = ('from PySide6.QtCore import QUrl\n'
             'from PySide6.QtGui import QGuiApplication\n'
             'from PySide6.QtQml import QQmlEngine, QQmlComponent\n'
             'app = QGuiApplication([])\n'
             'engine = QQmlEngine(); component = QQmlComponent(engine)\n'
             'component.setData(b"import QtQuick\\nItem {}", QUrl())\n'
             'assert component.create() is not None\n')
    try:
        result = subprocess.run([sys.executable, '-c', probe], capture_output=True, text=True,
                                env=engine_environment(), timeout=120)
    except (OSError, subprocess.SubprocessError) as exc:  # pragma: no cover - environment
        return f'QML engine could not be probed: {exc}'
    if result.returncode != 0:
        return ('no working QML engine (PySide6 with a usable Qt, or set IARCH_QML_PYTHONPATH '
                'and IARCH_QML_SHIM_DIR): ' + (result.stderr.strip().splitlines() or [''])[-1])
    return ''


ENGINE_UNAVAILABLE = probe_engine()


def qmllint_command() -> list:
    """The linter for the Qt in use, or [] when there is none.

    The interpreter that runs the linter must be the one that can import PySide6,
    so the launcher beside the wheel is preferred over whatever ``qmllint`` happens
    to be on PATH, and the engine environment is always supplied: a linter that
    cannot import its own Qt reports an error rather than a warning.
    """
    qt_path = os.environ.get('IARCH_QML_PYTHONPATH')
    candidates = []
    if qt_path:
        candidates.append(Path(qt_path) / 'bin' / 'pyside6-qmllint')
    candidates += [Path(found) for found in (shutil.which('pyside6-qmllint'),
                                            shutil.which('qmllint')) if found]
    for candidate in candidates:
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return [str(candidate)]
    return []


def _level_options(tool: str) -> list:
    """The linter's own ``--<warning> <level>`` switches, read from its help.

    Read rather than written down because the set changes between Qt releases: a
    spelled-out list fails with "Unknown option" on the next version instead of
    linting. Every switch found is forced to ``warning`` so no warning is silent.
    """
    help_text = subprocess.run([tool, '--help'], capture_output=True, text=True,
                               env=engine_environment(), timeout=60).stdout
    return re.findall(r'^\s+--([a-z][a-z-]+) <level>', help_text, re.M)


def qmllint(arguments) -> subprocess.CompletedProcess:
    """Run the linter with the engine environment, every warning at warning level."""
    command = qmllint_command()
    if not command:
        raise unittest.SkipTest('qmllint is not installed')
    levels = [option for name in _level_options(command[0]) for option in (f'--{name}', 'warning')]
    return subprocess.run(command + levels + [str(a) for a in arguments],
                          capture_output=True, text=True, env=engine_environment(), timeout=180)


def _requires_engine(function):
    return unittest.skipIf(bool(ENGINE_UNAVAILABLE), ENGINE_UNAVAILABLE)(function)


class QmlCase(unittest.TestCase):
    """Shared plumbing: run one harness, return its JSON payload."""

    def assert_engine(self):
        if ENGINE_UNAVAILABLE:
            self.skipTest(ENGINE_UNAVAILABLE)

    def run_harness(self, name: str, function: str = 'exercise', *arguments: str) -> dict:
        command = [sys.executable, '-c', DRIVER, str(STUBS), str(HARNESSES / name), function,
                   *arguments]
        result = subprocess.run(command, capture_output=True, text=True,
                                env=engine_environment(), timeout=180)
        payload_line = [line for line in result.stdout.splitlines() if line.startswith('{')]
        self.assertTrue(payload_line, f'no result from {name}:\n{result.stdout}\n{result.stderr}')
        payload = json.loads(payload_line[-1])
        self.assertTrue(payload['created'],
                        f'{name} did not load:\n  ' + '\n  '.join(payload['errors']))
        self.assertNotIn('call_error', payload, payload.get('call_error'))
        for noise in ('TypeError:', 'ReferenceError:', 'Cannot assign', 'Unable to assign'):
            self.assertNotIn(noise, result.stderr,
                             f'{name} produced a QML error:\n{result.stderr}')
        return payload

    def assert_harness_ok(self, name: str, function: str = 'exercise', *arguments: str):
        payload = self.run_harness(name, function, *arguments)
        self.assertEqual('ok', payload.get('result'), payload.get('result'))
        return payload


class TheComponentLibraryBuildsInARealEngine(QmlCase):
    """Task 3's acceptance item: the gallery shows every component, and they load."""

    def test_every_component_and_motion_helper_builds(self):
        self.assert_engine()
        payload = self.run_harness('ComponentGallery.qml')
        self.assertEqual('ok', payload.get('result'), payload.get('result'))
        self.assertEqual(56, payload.get('built'),
                         'the gallery must build every listed instance, not a subset')

    def test_the_gallery_covers_every_shipped_component(self):
        """A component added to the tree without a gallery entry fails here."""
        self.assert_engine()
        gallery = (HARNESSES / 'ComponentGallery.qml').read_text(encoding='utf-8')
        shipped = sorted(p.stem for p in (ROOT / 'iarch/shell/components').glob('*.qml'))
        motion = sorted(p.stem for p in (ROOT / 'iarch/shell/components/motion').glob('*.qml'))
        missing = [name for name in shipped + motion
                   if f'components/{name}.qml' not in gallery and f'components/motion/{name}.qml' not in gallery]
        self.assertEqual([], missing, f'the gallery does not build: {missing}')
        self.assertEqual(len(shipped) + len(motion) + 13, 56,
                         'component counts drifted; update the gallery and this number together')

    def test_components_stay_free_of_shell_imports(self):
        """The boundary that makes the gallery loadable at all."""
        for path in sorted((ROOT / 'iarch/shell/components').rglob('*.qml')):
            text = path.read_text(encoding='utf-8')
            with self.subTest(component=path.name):
                self.assertNotIn('import Quickshell', text)


class TheThemeRuntimeSwapsThemesInARealEngine(QmlCase):
    """Task 4's acceptance items: switch without restart; a broken pack keeps the old theme."""

    @classmethod
    def setUpClass(cls):
        if ENGINE_UNAVAILABLE:
            raise unittest.SkipTest(ENGINE_UNAVAILABLE)
        cls.temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        result = subprocess.run([sys.executable, str(PROJECTION_HELPER), '--reference-preview'],
                                capture_output=True, text=True, cwd=str(ROOT),
                                env=dict(os.environ, PYTHONPATH=str(ROOT)), timeout=120)
        if result.returncode != 0:
            raise unittest.SkipTest('the projection helper could not run: ' + result.stderr)
        cls.bundle = result.stdout.strip()

    def test_a_bundle_applies_and_a_broken_one_is_refused(self):
        self.assert_engine()
        self.assert_harness_ok('ThemeRuntimeHarness.qml', 'exercise', self.bundle)

    def test_the_bundle_it_applies_is_the_one_the_cli_produces(self):
        """The runtime is fed by the real helper, not by a hand-written fixture."""
        bundle = json.loads(self.bundle)
        self.assertEqual(1, bundle['schema_version'])
        self.assertEqual({'schema_version', 'theme', 'surfaces'}, set(bundle))
        self.assertEqual('dynamic-reference', bundle['theme']['id'])
        self.assertEqual({'bar', 'overview', 'sidebar-left', 'sidebar-right', 'dock', 'osk'},
                         set(bundle['surfaces']))

    def test_an_invalid_bundle_is_refused_before_any_token_changes(self):
        """Driven from Python so the refusal is asserted on the runtime, not the harness."""
        self.assert_engine()
        broken = json.loads(self.bundle)
        broken['theme']['palette']['accent'] = 'not-a-colour'
        driver = textwrap.dedent('''
            import json, sys
            from PySide6.QtCore import QUrl
            from PySide6.QtGui import QGuiApplication
            from PySide6.QtQml import QQmlEngine, QQmlComponent
            app = QGuiApplication([])
            engine = QQmlEngine(); engine.addImportPath(sys.argv[1])
            component = QQmlComponent(engine, QUrl.fromLocalFile(sys.argv[2]))
            obj = component.create()
            assert obj is not None, [e.toString() for e in component.errors()]
            good, bad = json.loads(sys.argv[3]), json.loads(sys.argv[4])
            accepted_good = obj.acceptBundle(good, True)
            id_after_good = obj.property("activeId")
            accepted_bad = obj.acceptBundle(bad, True)
            print(json.dumps({"good": accepted_good, "bad": accepted_bad,
                              "id": id_after_good, "id_now": obj.property("activeId"),
                              "error": obj.property("lastError")}))
        ''')
        bridge = HARNESSES / '_refusal_probe.qml'
        bridge.write_text(textwrap.dedent('''
            // Copyright (C) 2026 Safari — GPL-3.0-or-later
            // Temporary probe written by tests/test_shell_qml_engine.py.
            import QtQuick
            import "../../iarch/shell/runtime" as Runtime
            Item {
                id: probe
                property var registry: Runtime.SurfaceRegistry { }
                property var rt: Runtime.ThemeRuntime { surfaceRegistry: registry }
                property string activeId: ""
                property string lastError: ""
                function acceptBundle(bundle, noTransition) {
                    let accepted = probe.rt.acceptBundle(bundle, noTransition)
                    probe.activeId = probe.rt.activeId
                    probe.lastError = probe.rt.error
                    return accepted
                }
            }
        '''), encoding='utf-8')
        self.addCleanup(bridge.unlink, missing_ok=True)
        result = subprocess.run([sys.executable, '-c', driver, str(STUBS), str(bridge),
                                 self.bundle, json.dumps(broken)],
                                capture_output=True, text=True, env=engine_environment(), timeout=180)
        lines = [line for line in result.stdout.splitlines() if line.startswith('{')]
        self.assertTrue(lines, result.stdout + result.stderr)
        outcome = json.loads(lines[-1])
        self.assertTrue(outcome['good'], 'a valid bundle was refused')
        self.assertFalse(outcome['bad'], 'a bundle with an invented colour was accepted')
        self.assertEqual(outcome['id'], outcome['id_now'], 'a refused bundle changed the theme id')


class TheDocumentedHarnessesStillPass(QmlCase):
    """Every harness in tests/qml/ that was written for this shell, actually run."""

    #: Harness name -> the function it exposes. These were previously only ever
    #: read as text; the engine now executes them.
    HARNESSES = {
        'BarNavigationHarness.qml': 'exercise',
        'NotificationCardHarness.qml': 'exercise',
        'OverviewHarness.qml': 'exercise',
        'SurfaceEntranceHarness.qml': 'exercise',
        'TodoHarness.qml': 'exercise',
    }

    #: Harnesses driven from another module instead, with where:
    #: ``CompletionHarness`` and ``ServiceControlsHarness`` need a turn of the event
    #: loop or a signal emitted from Python, and ``AdapterHarness`` and
    #: ``CoreHarness`` need the bundle and the layer-shell boundary respectively.
    #: All four are executed by ``tests/test_shell_qml_adapters.py``.
    ELSEWHERE = ('AdapterHarness.qml', 'CompletionHarness.qml', 'CoreHarness.qml',
                 'ServiceControlsHarness.qml')
    #: Not a harness: the gallery is run by the budget test and its own suite.
    NOT_A_HARNESS = ('ComponentGallery.qml', 'ThemeRuntimeHarness.qml')

    def test_each_harness_returns_ok(self):
        self.assert_engine()
        for name, function in self.HARNESSES.items():
            with self.subTest(harness=name):
                self.assert_harness_ok(name, function)

    def test_every_harness_in_the_directory_is_accounted_for(self):
        """A harness nobody runs is a file, not a test.

        ``CompletionHarness.qml`` and ``ServiceControlsHarness.qml`` were both
        missing from the list above; the first only ever ran from a second module
        that always skipped. Reading the directory rather than trusting the
        hand-written list means the next harness cannot be added and forgotten.
        """
        documented = set(self.HARNESSES) | set(self.ELSEWHERE) | set(self.NOT_A_HARNESS)
        present = {path.name for path in HARNESSES.glob('*.qml')}
        self.assertEqual(set(), present - documented, 'harness present but accounted for nowhere')
        for name in self.ELSEWHERE:
            self.assertEqual(1, (ROOT / 'tests' / 'test_shell_qml_adapters.py')
                             .read_text(encoding='utf-8').count(name),
                             f'{name} is listed as covered elsewhere but is not named there')


class TheShellCoreCannotYetLoad(QmlCase):
    """The one honest limit, asserted so it cannot be forgotten.

    ``SurfaceWindow`` sets ``WlrLayershell.namespace`` and
    ``WlrLayershell.keyboardFocus``. Those are *attached* properties on a
    QQuickItem, and a pure-QML test double cannot provide attached properties — a
    singleton with that name resolves, but ``Thing.prop:`` then reports
    "Non-existent attached object". So the real ``ShellCore`` cannot be built
    without the Quickshell module itself, which needs a compositor. This test
    records that precisely: everything *around* the layer-shell window loads, and
    the window is the last unresolved piece.
    """

    def test_the_rest_of_the_pure_layer_loads_but_the_layer_shell_window_does_not(self):
        self.assert_engine()
        # Pure layers load, including every service that does not create a window.
        payload = self.run_harness('BarNavigationHarness.qml')
        self.assertEqual('ok', payload.get('result'))
        # And the window is exactly what refuses to build. This is the one place a
        # harness is expected not to create, so it is run directly rather than
        # through run_harness(), which asserts creation.
        command = [sys.executable, '-c', DRIVER, str(STUBS), str(HARNESSES / 'CoreHarness.qml'), '']
        result = subprocess.run(command, capture_output=True, text=True,
                                env=engine_environment(), timeout=180)
        lines = [line for line in result.stdout.splitlines() if line.startswith('{')]
        self.assertTrue(lines, result.stdout + result.stderr)
        window = json.loads(lines[-1])
        self.assertFalse(window['created'], 'the layer-shell window unexpectedly built')
        joined = ' '.join(window['errors'])
        self.assertIn('SurfaceWindow unavailable', joined)
        self.assertIn('Non-existent attached object', joined)
        # The marker is what keeps this from being a production bug: the switch
        # refuses the engine while this is true.
        self.assertIn('IARCH_SHELL_SKELETON_NOT_READY',
                      (ROOT / 'iarch/shell/shell.qml').read_text(encoding='utf-8'))


class TheStubsStayHonest(unittest.TestCase):
    """The doubles must never be mistaken for the real modules."""

    def test_every_stub_says_it_is_a_test_double(self):
        stubs = sorted(STUBS.rglob('*.qml'))
        self.assertGreaterEqual(len(stubs), 10)
        for path in stubs:
            text = path.read_text(encoding='utf-8')
            with self.subTest(stub=path.name):
                self.assertIn('test double', text.lower(),
                              f'{path.relative_to(ROOT)} must say it is a synthetic double')

    def test_no_stub_is_imported_by_the_shell(self):
        for path in sorted((ROOT / 'iarch/shell').rglob('*.qml')):
            self.assertNotIn('tests/qml/stubs', path.read_text(encoding='utf-8'),
                             f'{path.relative_to(ROOT)} imports a test double')


class TheLinterIsWiredUpCorrectly(unittest.TestCase):
    """Guards the guard: a linter that cannot run would make the lint test a no-op.

    The lint test in tests/test_shell_components.py spent its whole life passing
    ``-W 0``, a switch Qt 6.5 removed, so whenever a real linter was installed it
    failed -- and whenever one was not, it skipped. Both look like green. These
    assertions fix the two ways that can happen again.
    """

    def test_the_linter_is_found_and_actually_rejects_broken_qml(self):
        if not qmllint_command():
            self.skipTest('qmllint is not installed')
        with tempfile.TemporaryDirectory() as directory:
            broken = Path(directory) / 'Broken.qml'
            broken.write_text('import QtQuick\nItem { property int x: "not an int" }\n')
            good = Path(directory) / 'Good.qml'
            good.write_text('import QtQuick\nItem { property int x: 1 }\n')
            self.assertNotEqual(0, qmllint([broken]).returncode,
                               'the linter accepted QML that cannot compile')
            self.assertEqual(0, qmllint([good]).returncode)

    def test_the_environment_matches_the_interpreter_that_runs_the_linter(self):
        """A linter launched by a Python that lacks PySide6 reports an error, not a warning."""
        if not qmllint_command():
            self.skipTest('qmllint is not installed')
        if not os.environ.get('IARCH_QML_PYTHONPATH'):
            self.skipTest('no separate Qt prefix is configured')
        result = qmllint([HARNESSES / 'ComponentGallery.qml'])
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertNotIn('ModuleNotFoundError', result.stdout + result.stderr)


if __name__ == '__main__':
    unittest.main()
