// Copyright (C) 2026 Safari — GPL-3.0-or-later
// Pure bar navigation; inputs are registry state and orientation, output is a
// validated surface request. Does not create windows or depend on Quickshell.
pragma ComponentBehavior: Bound
import QtQuick
import "../components" as C
import "../runtime" as Runtime

Item {
    id: root
    property bool vertical: false
    property var surfaces: ({})
    signal toggleRequested(string name)
    readonly property var entries: [
        {name: "overview", label: "Overview", glyph: "▣"},
        {name: "sidebar-left", label: "Today", glyph: "◷"},
        {name: "sidebar-right", label: "System status", glyph: "≡"},
        {name: "dock", label: "Media", glyph: "♫"}
    ]
    function request(name) {
        let known = entries.some(function(entry) { return entry.name === name })
        let state = surfaces && surfaces[name]
        if (!known || !state || state.available !== true) return false
        toggleRequested(name)
        return true
    }
    Flow {
        anchors.fill: parent
        flow: root.vertical ? Flow.TopToBottom : Flow.LeftToRight
        spacing: Runtime.Theme.spacingSmall
        Repeater {
            model: root.entries
            C.IconButton {
                required property var modelData
                readonly property var surface: root.surfaces ? root.surfaces[modelData.name] : null
                visible: !!surface && surface.available === true
                enabled: visible
                width: visible ? implicitWidth : 0
                height: visible ? implicitHeight : 0
                iconText: modelData.glyph
                Accessible.name: modelData.label
                Accessible.description: surface && surface.visible ? "Open; activate to close" : "Closed; activate to open"
                Accessible.checkable: true
                Accessible.checked: !!surface && surface.visible === true
                onClicked: root.request(modelData.name)
            }
        }
    }
}
