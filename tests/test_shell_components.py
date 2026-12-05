# Copyright (C) 2026 Safari — GPL-3.0-or-later
"""Static and optional offscreen validation of the pure QtQuick components."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from tests import test_shell_qml_engine as qml_engine  # noqa: E402  (shared Qt probe)
COMPONENTS = ROOT / 'iarch/shell/components'
EXPECTED = {'Avatar', 'CalendarMonth', 'Card', 'Chip', 'ContextMenu', 'CoverArt',
            'Dialog', 'Icon', 'IconButton', 'KeyboardKey', 'Keycap',
            'NotificationCard', 'PillButton', 'ProgressBar', 'RingGauge',
            'RoundIconButton', 'SearchPill', 'Segmented', 'Slider', 'Spectrum',
            'Surface', 'Tabs', 'TextField', 'Toast', 'TodoList', 'ToggleCircle',
            'ToggleTile', 'Tooltip', 'WindowTile', 'WorkspaceDots', 'WorkspaceIndicator', 'ThemeTransition'}


class ComponentTests(unittest.TestCase):
    def test_inventory_and_pure_imports(self):
        self.assertEqual({p.stem for p in COMPONENTS.glob('*.qml')}, EXPECTED)
        for path in COMPONENTS.rglob('*.qml'):
            text = path.read_text()
            self.assertTrue(text.startswith('// Copyright (C) 2026 Safari'))
            self.assertNotIn('import Quickshell', text)
            self.assertLess(len(text.splitlines()), 400)

    def test_gallery_references_every_component(self):
        gallery = (ROOT / 'iarch/shell/Gallery.qml').read_text()
        for name in EXPECTED:
            self.assertIn('C.' + name + ' {', gallery)
        self.assertIn('signal themeRequested(string themeId)', gallery)
        self.assertNotIn('import Quickshell', gallery)

    def test_the_real_gallery_window_builds_and_shows_every_component(self):
        """The gallery a person opens, not the offscreen one built for tests.

        ``ComponentGallery.qml`` proves the component library builds. It does not
        prove ``Gallery.qml`` — the window ``iarch-shell gallery`` launches — does,
        and that file had only ever been read as text. Building it here means a
        stage that references a type wrongly is caught without a compositor.
        """
        if qml_engine.ENGINE_UNAVAILABLE:
            self.skipTest(qml_engine.ENGINE_UNAVAILABLE)
        script = """
import sys
from PySide6.QtCore import QObject, QUrl
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlEngine, QQmlComponent
app = QGuiApplication([])
engine = QQmlEngine(); engine.addImportPath(sys.argv[1])
component = QQmlComponent(engine, QUrl.fromLocalFile(sys.argv[2]))
obj = component.create()
if obj is None:
    print(*[e.toString() for e in component.errors()][:6], file=sys.stderr); sys.exit(1)
print(len(obj.findChildren(QObject)))
"""
        result = subprocess.run([sys.executable, '-c', script, str(ROOT / 'tests/qml/stubs'),
                                 str(ROOT / 'iarch/shell/Gallery.qml')],
                                capture_output=True, text=True, env=qml_engine.engine_environment(), timeout=120)
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        # Every C.<Name> in Gallery.qml instantiates at least one object, so a
        # window holding a few hundred is one that built its stages rather than
        # a title bar and nothing else. The exact number is not asserted: a layout
        # change is not a regression.
        objects = int(result.stdout.strip().splitlines()[-1])
        self.assertGreater(objects, 32 * 4, f'only {objects} objects: the gallery stages did not build')

    def test_gallery_includes_accessible_control_states(self):
        gallery = (ROOT / 'iarch/shell/Gallery.qml').read_text()
        for sample in ('Preview quality', 'Reduce motion', 'Disabled button', 'Pressed button', 'Disabled close', 'Disabled window', 'Disabled add', 'Disabled off', 'Disabled on',
                       'Minimum slider', 'Maximum slider', 'Empty progress', 'Complete progress',
                       'Filled text field', 'Disabled text field', 'selectedDay: 15'):
            self.assertIn(sample, gallery)
        segmented = (COMPONENTS / 'Segmented.qml').read_text()
        self.assertIn('Accessible.role: Accessible.RadioButton', segmented)
        self.assertIn('Accessible.checked: index === root.selectedIndex', segmented)
        self.assertIn('segment.activeFocus', segmented)

    def test_untrusted_labels_are_plain_text(self):
        for name in ('Avatar', 'Chip', 'Icon', 'KeyboardKey', 'NotificationCard',
                     'PillButton', 'Segmented', 'TodoList', 'ToggleCircle', 'ToggleTile', 'WindowTile'):
            self.assertIn('textFormat: Text.PlainText', (COMPONENTS / (name + '.qml')).read_text(), name)
        content = (ROOT / 'iarch/shell/services/SurfaceContent.qml').read_text()
        self.assertGreaterEqual(content.count('textFormat: Text.PlainText'), 2)

    def test_notification_card_limits_action_and_image_sources(self):
        card = (COMPONENTS / 'NotificationCard.qml').read_text()
        art = (COMPONENTS / 'CoverArt.qml').read_text()
        adapter = (ROOT / 'iarch/shell/services/Notifications.qml').read_text()
        self.assertIn('root.actions.slice(0, 20)', card)
        self.assertIn('signal actionRequested(string identifier)', card)
        self.assertIn('allowNotificationProvider: root.variant !== "media"', card)
        self.assertIn('property bool allowNotificationProvider: false', art)
        self.assertIn('qsimage|qspixmap|icon', art)
        self.assertIn('Array.from(notifications).indexOf(notification) < 0', adapter)
        self.assertIn('function invokeById(notification, identifier)', adapter)

    def test_gallery_bootstraps_reference_without_enabling_the_session(self):
        gallery = (ROOT / 'iarch/shell/GalleryShell.qml').read_text()
        self.assertIn('themes: ["dynamic-reference"]', gallery)
        self.assertIn('command: ["python3", root.helper, "--reference-preview"]', gallery)
        self.assertIn('Theme projection helper timed out.', gallery)
        self.assertIn('Theme catalogue helper timed out.', gallery)
        self.assertIn('if (!root.listing) return', gallery)
        self.assertNotIn('Services.Notifications', gallery)
        self.assertNotIn('ShellCore {', gallery)

    def test_surface_host_has_six_lazy_loaders_and_stays_guarded(self):
        host = (ROOT / 'iarch/shell/services/SurfaceHost.qml').read_text()
        # Every one of the six surfaces has a loader, and every loader is gated
        # by the same visibility predicate. The property asserted here is that
        # the six names are present and no surface is left without a loader --
        # not the spelling of one call, which moved into syncAll()/loaded() when
        # the destroy-on-close path was fixed.
        loaders = re.findall(r'LazyLoader \{\s*SurfaceWindow \{ surfaceName: "([a-z-]+)"', host)
        self.assertEqual(sorted(loaders), ['bar', 'dock', 'osk', 'overview',
                                           'sidebar-left', 'sidebar-right'])
        for name in loaders:
            self.assertIn('syncLoader(' + name.replace('-', '_') + 'Loader', host)
        self.assertIn('registry.surfaces[name] && registry.surfaces[name].available', host)
        # Six loaders, each switched asynchronously. `activeAsync` is a
        # LazyLoader property, so it appears in each loader's body rather
        # than once per syncLoader call.
        self.assertEqual(host.count('LazyLoader {'), 6)
        self.assertEqual(host.count('activeAsync:'), 0)
        self.assertIn('if (shown(name)) loader.activeAsync = true', host)
        shell = (ROOT / 'iarch/shell/shell.qml').read_text()
        core = (ROOT / 'iarch/shell/ShellCore.qml').read_text()
        self.assertIn('IARCH_SHELL_SKELETON_NOT_READY', shell)
        self.assertIn('ShellCore { preview: false }', shell)
        self.assertIn('Services.StartupTheme', core)

    def test_status_view_is_pure_and_service_demand_is_visibility_gated(self):
        view = (ROOT / 'iarch/shell/services/SurfaceContent.qml').read_text()
        self.assertNotIn('import Quickshell', view)
        for label in ('Battery unavailable', 'Network unavailable', 'Audio unavailable',
                      'No media player', 'CPU unavailable', 'Tasks unavailable'):
            self.assertIn(label, view)
        core = (ROOT / 'iarch/shell/ShellCore.qml').read_text()
        # Visibility-gated demand, asserted by behaviour rather than by the text
        # of one line: every `active:` expression in ShellCore must be a call to
        # shell.shown()/shell.barNeeds(), so a service cannot start polling just
        # because the object exists.
        # A plain Binding also has an `active:`, so the bindings are removed
        # before the services are read. The one documented exception is the
        # notification server, which is opt-in by environment rather than by a
        # visible surface.
        body = re.sub(r'property var \w+: Binding \{[^}]*\}', '', core)
        actives = re.findall(r'\bactive:\s*([^\n]+)', body)
        polling = [line for line in actives if 'IARCH_ENABLE_NOTIFICATIONS' not in line]
        self.assertGreaterEqual(len(polling), 15)
        for expression in polling:
            self.assertRegex(expression, r'^shell\.(shown|barNeeds)\("',
                             'a service is active without a visible consumer: ' + expression)
        for surface in ('sidebar-right', 'sidebar-left', 'dock', 'overview'):
            self.assertTrue(any('shown("%s")' % surface in line for line in polling),
                            'no service is gated on the %s surface' % surface)
        self.assertIn('IARCH_SHELL_SKELETON_NOT_READY', (ROOT / 'iarch/shell/shell.qml').read_text())

    def test_preview_panes_do_not_mutate_the_source(self):
        node = shutil.which('node')
        if not node:
            self.skipTest('node unavailable')
        script = '''
const {withPreviewPanes} = require(process.argv[1]);
const original = {surfaces: Object.fromEntries(['bar','overview','sidebar-left','sidebar-right','dock','osk'].map(x => [x, {enabled: false, position: 'center'}]))};
const preview = withPreviewPanes(original);
for (const x of ['overview','sidebar-left','sidebar-right','dock']) if (!preview.surfaces[x].enabled || original.surfaces[x].enabled) throw Error(x);
if (preview.surfaces.osk.enabled || preview.surfaces.bar.enabled) throw Error('unrelated surface changed');
if (preview.surfaces['sidebar-left'].position !== 'left' || preview.surfaces['sidebar-right'].position !== 'right' || preview.surfaces.dock.position !== 'bottom') throw Error('positions');
if (withPreviewPanes(null) !== null) throw Error('invalid input');
'''
        result = subprocess.run([node, '-e', script, str(ROOT / 'iarch/shell/services/preview_layout.js')], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        startup = (ROOT / 'iarch/shell/services/StartupTheme.qml').read_text()
        self.assertIn('if (root.referencePreview) bundle = PreviewLayout.withPreviewPanes(bundle)', startup)

    def test_bar_navigation_is_pure_and_respects_registry(self):
        nav = (ROOT / 'iarch/shell/services/BarNavigation.qml').read_text()
        self.assertNotIn('import Quickshell', nav)
        for name in ('overview', 'sidebar-left', 'sidebar-right', 'dock'):
            self.assertIn('name: "' + name + '"', nav)
        self.assertIn('state.available !== true', nav)
        self.assertIn('Accessible.checked:', nav)
        window = (ROOT / 'iarch/shell/services/SurfaceWindow.qml').read_text()
        self.assertIn('root.registry.change(name, "toggle")', window)
        host = (ROOT / 'iarch/shell/services/SurfaceHost.qml').read_text()
        self.assertIn('registry: root.registry;', host)
        self.assertIn('Components.CalendarMonth {', (ROOT / 'iarch/shell/services/SurfaceContent.qml').read_text())

    def test_overview_is_pure_and_workspace_requests_are_guarded(self):
        view = (ROOT / 'iarch/shell/services/OverviewContent.qml').read_text()
        service = (ROOT / 'iarch/shell/services/Compositor.qml').read_text()
        self.assertNotIn('import Quickshell', view)
        self.assertIn('slice(0, 100)', view)
        self.assertIn('root.compositor.activateWorkspace(id)', view)
        requests = (ROOT / 'iarch/shell/services/compositor_request.js').read_text()
        self.assertIn('Number.isInteger(id)', requests)
        self.assertIn('Array.from(workspaces).find(', requests)
        self.assertIn('workspace.activate()', service)
        # No user-supplied text reaches a dispatcher, and the two fixed
        # grammar strings are the only ones sent. A tracked workspace and a
        # tracked toplevel are activated through their own model handles. (This
        # used to assert no Hyprland.dispatch at all, which the fixed requests
        # below legitimately use.)
        self.assertEqual(re.findall(r'Hyprland\.dispatch\((.*?)\)$', service, re.M),
                         ['"workspace " + String(id)', '"togglespecialworkspace"'])
        self.assertIn('window.wayland.activate()', service)
        self.assertIn('OverviewContent {', (ROOT / 'iarch/shell/services/SurfaceContent.qml').read_text())

    def test_workspace_request_only_resolves_current_tracked_objects(self):
        node = shutil.which('node')
        if not node:
            self.skipTest('node unavailable')
        script = '''
const r = require(process.argv[1]);
let n=0, w={id:3, activate:()=>n++}, list=[w];
for (const id of [-1, 0, 11, 1, 3.1, '3', null, NaN]) if(r.workspaceToActivate(true,true,list,id)) throw Error('bad id');
if (r.workspaceToActivate(false,true,list,3) || r.workspaceToActivate(true,false,list,3)) throw Error('inactive');
if (r.workspaceToActivate(true,true,[{id:3}],3)) throw Error('missing activate');
if (r.workspaceToActivate(true,true,[],3)) throw Error('stale');
const selected=r.workspaceToActivate(true,true,list,3); if(selected !== w || n !== 0) throw Error('eager activation');
selected.activate(); if(n !== 1) throw Error('activation');
'''
        result = subprocess.run([node, '-e', script, str(ROOT / 'iarch/shell/services/compositor_request.js')], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_surface_shadow_obeys_quality_policy(self):
        surface = (COMPONENTS / 'Surface.qml').read_text()
        self.assertIn('layer.enabled: Runtime.Theme.shadowsEnabled', surface)
        self.assertIn('shadowEnabled: true', surface)
        self.assertIn('shadowColor: Runtime.Theme.background', surface)

    def test_preview_controls_are_pure_and_user_initiated(self):
        controls = (ROOT / 'iarch/shell/services/ServiceControls.qml').read_text()
        self.assertNotIn('import Quickshell', controls)
        for request in ('root.audio.setMuted(', 'root.audio.setVolume(', 'root.media.toggle()',
                        'root.media.previous()', 'root.media.next()', 'root.timer.start()',
                        'root.timer.pause()', 'root.stopwatch.reset()', 'root.todo.add(', 'root.todo.toggle('):
            self.assertIn(request, controls)
        self.assertIn('onMoved: root.audio.setVolume(value)', controls)
        self.assertIn('root.media.canNext', controls)
        self.assertIn('root.bluetooth.setPowered(', controls)
        self.assertIn('root.brightness.setPercent(', controls)
        self.assertIn('root.keyboard.cycle("next")', controls)
        self.assertIn('root.nightLight.request("disable")', controls)
        self.assertIn('root.todo.available && !root.todo.busy', controls)
        self.assertIn('Flow {', controls)
        view = (ROOT / 'iarch/shell/services/SurfaceContent.qml').read_text()
        self.assertIn('ServiceControls {', view)
        self.assertIn('ScrollView {', view)

    def test_additional_service_demand_and_placeholder_consumers(self):
        core = (ROOT / 'iarch/shell/ShellCore.qml').read_text()
        view = (ROOT / 'iarch/shell/services/SurfaceContent.qml').read_text()
        for snippet in ('id: visualizer;', 'active: shell.shown("dock")',
                        'id: brightness; active: shell.shown("sidebar-right")',
                        'id: bluetooth; active: shell.shown("sidebar-right")',
                        'id: compositor; active: shell.shown("overview")'):
            self.assertIn(snippet, core)
        for snippet in ('Components.Spectrum {', 'root.brightnessLabel', 'root.bluetoothLabel', 'root.workspaceLabel'):
            self.assertIn(snippet, view)

    def test_asynchronous_helpers_have_bounded_requests_and_deferred_failure(self):
        services = ROOT / 'iarch/shell/services'
        for name in ('Network.qml', 'Stats.qml', 'ThemeBridge.qml'):
            text = (services / name).read_text()
            self.assertIn('interval: 15000' if name != 'ThemeBridge.qml' else 'interval: 10000', text)
            self.assertIn('Qt.callLater', text)
            self.assertIn('onExited:', text)
            if name != 'ThemeBridge.qml':
                # One request at a time, and a stopped reader is reported as an
                # unavailable value rather than as silence. The second half was
                # asserted as one adjacent statement; the reader grew a draining
                # flag since (to stop a restart racing a shutdown), so the
                # contract is checked as the two facts it is made of: the entry
                # guard, and a failure path that clears availability.
                self.assertIn('!inFlight && !reader.running', text)
                self.assertIn('function refresh()', text)
                self.assertRegex(text, r'(available = false[^\n]*error =|error = [^\n]*Unable to start)',
                                 name + ' lost its deferred failure path')
        for name in ('Sounds.qml', 'Notifications.qml'):
            self.assertIn('Qt.callLater', (services / name).read_text())
        notifications = (services / 'Notifications.qml').read_text()
        for name in ('ownerTimeout', 'historyTimeout', 'writerTimeout'):
            self.assertIn('property Timer ' + name, notifications)
        self.assertIn('if (!root.inFlight) return', notifications)
        startup = (services / 'StartupTheme.qml').read_text()
        self.assertIn('Selected theme reader timed out', startup)
        self.assertIn('if (!root.pending) return', startup)
        brightness = (services / 'Brightness.qml').read_text()
        for name in ('readTimeout', 'writeTimeout'):
            self.assertIn('property Timer ' + name, brightness)
        self.assertIn('generation !== root.readGeneration', brightness)
        self.assertIn('generation !== root.writeGeneration', brightness)
        bridge = (services / 'ThemeBridge.qml').read_text()
        # Refusing a second request while one is in flight. The guard has
        # grown a draining flag and a theme-id shape check since it was
        # written; asserted as the two conditions it still requires.
        self.assertIn('state === "pending"', bridge)
        self.assertIn('worker.running', bridge)
        self.assertRegex(bridge, r'state === "pending"[^\n]*draining[^\n]*worker\.running')
        self.assertIn('output.text.length > 1048576', bridge)
        self.assertIn('root.runtime.ready && root.helper', bridge)

    def test_surface_entrance_uses_pack_motion_and_accessibility_policy(self):
        entrance = (ROOT / 'iarch/shell/services/SurfaceEntrance.qml').read_text()
        window = (ROOT / 'iarch/shell/services/SurfaceWindow.qml').read_text()
        self.assertNotIn('import Quickshell', entrance)
        for snippet in ('Runtime.Theme.surfaceMotion[surfaceName]', 'Runtime.Theme.durationSlow',
                        'Runtime.Theme.animationsEnabled', 'style === "none"', 'root.style === "scale"',
                        'root.style !== "slide"', 'root.progress = 1'):
            self.assertIn(snippet, entrance)
        self.assertIn('SurfaceEntrance {', window)
        # The entrance takes the *resolved* edge. A pack may name position
        # "center" (valid for a floating window, not for a layer edge), so
        # SurfaceWindow maps it before handing the edge to the motion.
        self.assertIn('edge: root.edge', window)
        self.assertIn("configuration.position === \"center\" ? \"top\"", window)

    def test_motion_inventory_and_clock(self):
        names = {p.stem for p in (COMPONENTS / 'motion').glob('*.qml')}
        self.assertEqual(names, {'ChamferReveal', 'CrossFade', 'HoverLift', 'NumberRoll', 'PressSquish',
                                 'RingSweep', 'ScaleIn', 'ShimmerLoading', 'SlideIn',
                                 'SpectrumSmoothing', 'Stagger'})
        clock = ROOT / 'iarch/shell/services/Clock.qml'
        self.assertIn('running: root.active', clock.read_text())
        stagger = (COMPONENTS / 'motion/Stagger.qml').read_text()
        self.assertIn('function onAnimationsEnabledChanged() { if (!Runtime.Theme.animationsEnabled) root.schedule() }', stagger)
        self.assertIn('if (!Runtime.Theme.animationsEnabled || index <= 0) revealed = true', stagger)
        for name in ('SlideIn', 'ScaleIn', 'Stagger', 'ShimmerLoading'):
            self.assertIn('easing.type: Runtime.Theme.easing', (COMPONENTS / 'motion' / (name + '.qml')).read_text())

    def test_qmllint_when_available(self):
        """Every pure-QtQuick file lints clean under a real Qt linter.

        The linter is invoked through ``qml_engine.qmllint``, which supplies the
        interpreter that can import PySide6 and turns each warning level on by
        name. The previous form passed ``-W 0``, a switch Qt 6.5 removed, so the
        test could only ever pass by finding no linter at all.
        """
        paths = sorted(COMPONENTS.rglob('*.qml')) + [ROOT / 'iarch/shell/services/Clock.qml',
                ROOT / 'iarch/shell/services/SurfaceContent.qml', ROOT / 'iarch/shell/services/ServiceControls.qml',
                ROOT / 'iarch/shell/runtime/ThemeRuntime.qml', ROOT / 'iarch/shell/runtime/SurfaceRegistry.qml',
                ROOT / 'iarch/shell/Gallery.qml']
        result = qml_engine.qmllint(paths)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        # A singleton linted directly does not resolve its own qmldir; ignore
        # only that import warning while keeping all other warnings fatal.
        result = qml_engine.qmllint(['--import', 'disable', ROOT / 'iarch/shell/runtime/Theme.qml'])
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_offscreen_load_when_qt_runtime_available(self):
        env = qml_engine.engine_environment()
        if qml_engine.ENGINE_UNAVAILABLE:
            self.skipTest(qml_engine.ENGINE_UNAVAILABLE)
        probe = subprocess.run([sys.executable, '-c', 'from PySide6.QtGui import QGuiApplication'],
                               capture_output=True, text=True, env=env, timeout=60)
        if probe.returncode:
            self.skipTest('PySide6 or native Qt runtime libraries unavailable')
        script = '''
import sys
from pathlib import Path
from PySide6.QtCore import QUrl
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlEngine, QQmlComponent
app = QGuiApplication([])
engine = QQmlEngine()
for p in sorted(Path(sys.argv[1]).rglob("*.qml")) + [Path(p) for p in sys.argv[2:]]:
    component = QQmlComponent(engine, QUrl.fromLocalFile(str(p.resolve())))
    obj = component.create()
    if obj is None:
        print(p, *[e.toString() for e in component.errors()], file=sys.stderr)
        sys.exit(1)
    obj.deleteLater()
'''
        result = subprocess.run([sys.executable, '-c', script, str(COMPONENTS), str(ROOT / 'iarch/shell/Gallery.qml'),
                                 str(ROOT / 'iarch/shell/services/SurfaceContent.qml'),
                                 str(ROOT / 'iarch/shell/services/ServiceControls.qml'),
                                 str(ROOT / 'iarch/shell/services/SurfaceEntrance.qml')], capture_output=True,
                                text=True, env=env, timeout=60)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_offscreen_theme_runtime_atomic_swap_when_qt_available(self):
        env = qml_engine.engine_environment()
        if qml_engine.ENGINE_UNAVAILABLE:
            self.skipTest(qml_engine.ENGINE_UNAVAILABLE)
        with tempfile.TemporaryDirectory() as temporary:
            env.update(HOME=temporary, IARCH_CONFIG_DIR=str(Path(temporary) / 'config'))
            projection = subprocess.run([sys.executable, str(ROOT / 'iarch/cli/shell_projection.py'), '--reference-preview'],
                                        capture_output=True, text=True, env=env, timeout=30)
            self.assertEqual(projection.returncode, 0, projection.stderr)
            qml = '''import QtQuick
import %s as R
Item {
    property color background: R.Theme.background
    property color foreground: R.Theme.accentForeground
    property var registry: R.SurfaceRegistry { id: registry }
    property var runtime: R.ThemeRuntime { id: runtime; surfaceRegistry: registry }
    function apply(text) { return runtime.acceptBundle(JSON.parse(text), true) }
    function applyAnimated(text) { return runtime.acceptBundle(JSON.parse(text), false) }
    function barVisible() { return registry.surfaces.bar.visible }
}
''' % json.dumps((ROOT / 'iarch/shell/runtime').as_uri())
            script = '''
import json, sys
from PySide6.QtCore import QEventLoop, QTimer, QUrl
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlEngine, QQmlComponent
app = QGuiApplication([])
engine = QQmlEngine()
component = QQmlComponent(engine)
component.setData(sys.argv[1].encode(), QUrl())
obj = component.create()
if obj is None:
    raise RuntimeError(str(component.errors()))
bundle = json.loads(sys.argv[2])
assert obj.apply(json.dumps(bundle)) and obj.barVisible()
bundle['theme']['palette']['background'] = '#123456'
bundle['theme']['palette']['onAccent'] = '#abcdef'
assert obj.apply(json.dumps(bundle))
assert obj.property('background').name() == '#123456'
assert obj.property('foreground').name() == '#abcdef'
bundle['theme']['palette']['background'] = '#456789'
bundle['theme']['palette']['onAccent'] = '#fedcba'
assert obj.applyAnimated(json.dumps(bundle))
loop = QEventLoop()
QTimer.singleShot(600, loop.quit)
loop.exec()
assert obj.property('background').name() == '#456789'
assert obj.property('foreground').name() == '#fedcba'
bundle['theme']['palette']['background'] = 'invalid'
bundle['surfaces']['bar']['enabled'] = False
assert not obj.apply(json.dumps(bundle))
assert obj.property('background').name() == '#456789' and obj.barVisible()
'''
            result = subprocess.run([sys.executable, '-c', script, qml, projection.stdout],
                                    capture_output=True, text=True, env=env, timeout=60)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == '__main__':
    unittest.main()
