// Copyright (C) 2026 Safari — GPL-3.0-or-later
// Pure preview with fake compositor state, without a compositor connection.
import QtQuick
import "../../iarch/shell/services" as Services

Item {
    id: root
    property int requests: 0
    property int requested: 0
    property var adapter: QtObject {
        property bool available: true
        property var workspaces: [{id: 1}, {id: 3}]
        property var focusedWorkspace: ({id: 3})
        property var windows: [{title: "Example"}, {title: "<b>Plain</b>"}]
        function activateWorkspace(id) { root.requests++; root.requested = id; return true }
    }
    Services.OverviewContent { id: overview; width: 340; compositor: root.adapter }
    function exercise() {
        if (requests !== 0 || overview.selected !== 3 || overview.windows.length !== 2 || overview.workspaces.length !== 2) return "invalid initial model"
        root.adapter.available = false
        if (overview.workspaces.length !== 0 || overview.windows.length !== 0) return "unavailable model retained"
        return "ok"
    }
}
