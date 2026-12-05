// Copyright (C) 2026 Safari — GPL-3.0-or-later
// Pure 5-by-2 workspace overview. Inputs are tracked workspace/window objects;
// output consists solely of requested actions. No thumbnails are captured.
// Layer-shell focus, compositor data and rendering are UNTESTED-LIVE.
pragma ComponentBehavior: Bound
import QtQuick
import "../components" as C
import "../runtime" as Runtime
import "../runtime/workspace_state.js" as State

FocusScope {
    id: root
    property var compositor: null
    property var launcher: null
    property string variant: "grid-plain"
    property int selected: compositor && compositor.focusedWorkspace && compositor.focusedWorkspace.id >= 1 && compositor.focusedWorkspace.id <= 10 ? compositor.focusedWorkspace.id : 1
    readonly property var windows: compositor && compositor.available ? Array.from(compositor.windows).filter(function(w) { return !!w }).slice(0, 200) : []
    readonly property string query: search.text.trim().toLocaleLowerCase()
    signal closeRequested()
    Connections {
        target: root.launcher
        function onLaunched(id) { if (root.visible) root.closeRequested() }
    }
    function windowsFor(id) {
        return windows.filter(function(w) {
            let workspace = w.workspace && w.workspace.id
            let title = String(w.title || "").toLocaleLowerCase()
            let app = String(w.wayland && w.wayland.appId || "").toLocaleLowerCase()
            return workspace === id && (!root.query || title.indexOf(root.query) >= 0 || app.indexOf(root.query) >= 0)
        }).slice(0, 24)
    }
    function moveSelection(direction) {
        let next = State.select(selected, direction)
        if (next !== null) selected = next
    }
    function activate(id) {
        if (compositor && compositor.requestWorkspace(id)) closeRequested()
    }
    Keys.onEscapePressed: function(event) { root.closeRequested(); event.accepted = true }
    Keys.onLeftPressed: function(event) { root.moveSelection("left"); event.accepted = true }
    Keys.onRightPressed: function(event) { root.moveSelection("right"); event.accepted = true }
    Keys.onUpPressed: function(event) { root.moveSelection("up"); event.accepted = true }
    Keys.onDownPressed: function(event) { root.moveSelection("down"); event.accepted = true }
    Keys.onReturnPressed: function(event) { root.activate(root.selected); event.accepted = true }
    Column {
        anchors.fill: parent
        anchors.margins: Runtime.Theme.spacingLarge
        spacing: Runtime.Theme.spacingMedium
        C.SearchPill {
            id: search
            anchors.horizontalCenter: parent.horizontalCenter
            width: Math.min(420, parent.width)
            maximumLength: 128
            onTextChanged: if (root.launcher && root.visible) root.launcher.search(text)
            Keys.onEscapePressed: function(event) { root.closeRequested(); event.accepted = true }
            Keys.onDownPressed: function(event) { root.forceActiveFocus(); event.accepted = true }
        }
        Text {
            width: parent.width
            visible: !root.compositor || !root.compositor.available
            height: visible ? implicitHeight : 0
            text: "Compositor unavailable"
            textFormat: Text.PlainText; color: Runtime.Theme.secondary; font.family: Runtime.Theme.fontUi
        }
        Grid {
            id: grid
            width: parent.width
            height: Math.max(0, parent.height - search.height - Runtime.Theme.spacingLarge * 2 - (appResults.visible ? appResults.height + Runtime.Theme.spacingMedium : 0))
            columns: 5
            spacing: Runtime.Theme.spacingSmall
            Repeater {
                model: 10
                Rectangle {
                    id: tile
                    required property int index
                    readonly property int workspaceId: index + 1
                    readonly property var matchingWindows: root.windowsFor(workspaceId)
                    width: Math.max(0, (grid.width - grid.spacing * 4) / 5)
                    height: Math.max(0, (grid.height - grid.spacing) / 2)
                    color: Runtime.Theme.surface
                    radius: Runtime.Theme.radiusMedium
                    border.width: root.selected === workspaceId ? 2 : (root.variant === "grid-bordered" ? 1 : 0)
                    border.color: root.selected === workspaceId ? Runtime.Theme.accent : Runtime.Theme.outline
                    clip: true
                    Accessible.role: Accessible.Button
                    Accessible.name: "Workspace " + workspaceId
                    MouseArea {
                        anchors.fill: parent
                        onClicked: { root.selected = tile.workspaceId; root.activate(tile.workspaceId) }
                    }
                    Column {
                        anchors.fill: parent
                        anchors.margins: Runtime.Theme.spacingSmall
                        spacing: Runtime.Theme.spacingSmall
                        Text { text: String(tile.workspaceId); color: Runtime.Theme.text; font.family: Runtime.Theme.fontDisplay; font.bold: true }
                        Repeater {
                            model: tile.matchingWindows
                            C.WindowTile {
                                required property var modelData
                                width: parent.width
                                height: Math.min(44, Math.max(22, (tile.height - 32) / Math.max(1, tile.matchingWindows.length)))
                                text: String(modelData.title || "Untitled window").slice(0, 300)
                                iconText: "□"
                                onClicked: {
                                    if (root.compositor && root.compositor.focusWindow(modelData)) root.closeRequested()
                                }
                            }
                        }
                    }
                }
            }
        }
        LauncherResults {
            id: appResults
            width: parent.width
            visible: root.query.length > 0 && !!root.launcher
            height: visible ? Math.min(implicitHeight, parent.height * 0.25) : 0
            clip: true
            launcher: root.launcher
        }
    }
    onVisibleChanged: if (visible) search.forceActiveFocus()
    Component.onCompleted: if (visible) search.forceActiveFocus()
}
