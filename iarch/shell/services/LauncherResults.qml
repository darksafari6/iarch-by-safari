// Copyright (C) 2026 Safari — GPL-3.0-or-later
// Pure list of local desktop-entry search results. Selection emits a request;
// the helper revalidates the entry before starting it. UNTESTED-LIVE.
pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls
import "../components" as C
import "../runtime" as Runtime

Column {
    id: root
    property var launcher: null
    spacing: Runtime.Theme.spacingSmall
    Text {
        width: root.width
        text: root.launcher && root.launcher.error ? root.launcher.error : "Applications"
        textFormat: Text.PlainText
        color: root.launcher && root.launcher.error ? Runtime.Theme.error : Runtime.Theme.secondary
        font.family: Runtime.Theme.fontUi
        elide: Text.ElideRight
    }
    Flow {
        width: root.width
        spacing: Runtime.Theme.spacingSmall
        Repeater {
            model: root.launcher && root.launcher.available ? root.launcher.results.slice(0, 12) : []
            C.PillButton {
                required property var modelData
                text: String(modelData.name || "Application").slice(0, 100)
                enabled: !!root.launcher && !root.launcher.busy
                onClicked: root.launcher.launch(modelData.id)
            }
        }
    }
}
