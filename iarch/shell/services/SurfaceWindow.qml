// Copyright (C) 2026 Safari — GPL-3.0-or-later
// Minimal shell-core placeholder; full surfaces are supplied by later parts.
// UNTESTED-LIVE: panel geometry and exclusion require a compositor session.
import QtQuick
import Quickshell
import Quickshell.Wayland
import "../runtime" as Runtime
import "../components" as C

PanelWindow {
    id: root
    property string surfaceName: ""
    property var configuration: ({position: "center", variant: "default"})
    property var services: ({})
    property var registry: null
    property var themeRuntime: null
    property bool preview: false
    readonly property bool vertical: configuration.position === "left" || configuration.position === "right"
    readonly property bool bar: surfaceName === "bar"
    readonly property bool overview: surfaceName === "overview"
    // Distinct namespaces permit opt-in compositor layer styling. Preview
    // windows use different names so they never inherit session reservations.
    WlrLayershell.namespace: (preview ? "ishell-preview-" : "ishell-") + surfaceName
    // Interactive bar controls need keyboard focus as well as pointer access.
    // OnDemand avoids taking exclusive focus from normal application windows.
    // Compositor-specific focus behavior remains UNTESTED-LIVE.
    WlrLayershell.keyboardFocus: WlrKeyboardFocus.OnDemand
    implicitWidth: bar ? (vertical ? 56 : 600) : 360
    implicitHeight: bar ? (vertical ? 600 : 52) : 300
    anchors.top: overview || configuration.position === "top" || (bar && vertical)
    anchors.bottom: overview || configuration.position === "bottom" || (bar && vertical)
    anchors.left: overview || configuration.position === "left" || (bar && !vertical)
    anchors.right: overview || configuration.position === "right" || (bar && !vertical)
    // A preview may overlay a running shell but must not reserve screen space.
    exclusiveZone: !preview && bar ? (vertical ? implicitWidth : implicitHeight) : 0
    // The compositor receives a transparent window while the pure surface
    // paints the selected style, border and shape from the theme tokens.
    color: "transparent"
    C.Surface {
        anchors.fill: parent
        surfaceStyle: Runtime.Theme.tokens.surfaceStyle
    }
    SurfaceEntrance {
        anchors.fill: parent
        surfaceName: root.surfaceName
        edge: root.configuration.position
        SurfaceContent {
            anchors.fill: parent
            surfaceName: root.surfaceName
            vertical: root.vertical
            barVariant: root.configuration.variant || "default"
            barOrder: root.configuration.order || []
            overviewVariant: root.configuration.variant || "grid-plain"
            services: root.services
            surfaces: root.registry ? root.registry.surfaces : ({})
            onToggleRequested: function(name) { if (root.registry) root.registry.change(name, "toggle") }
            onCloseRequested: if (root.registry) root.registry.change(root.surfaceName, "close")
        }
    }
    C.ThemeTransition { id: transition; anchors.fill: parent; z: 100 }
    Connections {
        target: root.themeRuntime
        function onTransitionRequested(style, previousBackground) { transition.play(style, previousBackground) }
    }
}
