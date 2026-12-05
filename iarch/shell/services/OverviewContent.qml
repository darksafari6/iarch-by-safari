// Copyright (C) 2026 Safari — GPL-3.0-or-later
// Read-only compositor overview with explicit workspace activation requests.
// Inputs: an adapter. Output: user-requested activation of a known workspace.
// QtQuick-only; live compositor models and geometry are UNTESTED-LIVE.
pragma ComponentBehavior: Bound
import QtQuick
import "../components" as C
import "../runtime" as Runtime

Column {
    id: root
    property var compositor: null
    readonly property var workspaces: compositor && compositor.available ? Array.from(compositor.workspaces).filter(function(w) { return w && Number.isInteger(w.id) && w.id >= 1 && w.id <= 10 }) : []
    readonly property var windows: compositor && compositor.available ? Array.from(compositor.windows).filter(function(w) { return !!w }).slice(0, 100) : []
    readonly property int selected: compositor && compositor.focusedWorkspace && compositor.focusedWorkspace.id >= 1 && compositor.focusedWorkspace.id <= 10 ? compositor.focusedWorkspace.id : 1
    spacing: Runtime.Theme.spacingMedium
    C.WorkspaceIndicator {
        enabled: !!root.compositor && root.compositor.available
        opacity: enabled ? 1 : 0.55
        current: root.selected
        occupied: root.workspaces.map(function(w) { return w.id })
        onWorkspaceRequested: function(id) { if (root.compositor) root.compositor.activateWorkspace(id) }
    }
    Text {
        width: root.width
        visible: !root.compositor || !root.compositor.available
        height: visible ? implicitHeight : 0
        text: "Compositor unavailable"
        textFormat: Text.PlainText
        color: Runtime.Theme.text
        font.family: Runtime.Theme.fontUi
    }
    Text {
        width: root.width
        visible: !!root.compositor && root.compositor.available && root.windows.length === 0
        height: visible ? implicitHeight : 0
        text: "No open windows"
        textFormat: Text.PlainText
        color: Runtime.Theme.secondary
        font.family: Runtime.Theme.fontUi
    }
    Repeater {
        model: root.windows
        C.WindowTile {
            required property var modelData
            width: root.width
            implicitHeight: 48
            // Window activation is not exposed until a safe verified adapter exists.
            enabled: false
            text: String(modelData.title || "Untitled window").slice(0, 300)
            iconText: "□"
        }
    }
}
