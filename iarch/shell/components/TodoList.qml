// Copyright (C) 2026 Safari — GPL-3.0-or-later
pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls
import "../runtime" as Runtime

ListView {
    id: root
    property var items: []
    signal toggled(string itemId, bool done)
    model: items
    clip: true
    implicitWidth: 240
    implicitHeight: 160
    delegate: CheckBox {
        id: check
        required property var modelData
        width: root.width
        text: String(modelData.text || "")
        checked: modelData.done === true
        // Keep the last accepted model visible until the asynchronous store
        // confirms a change. A failed request must not look successful.
        onClicked: {
            let requested = checked
            checked = Qt.binding(function() { return check.modelData.done === true })
            root.toggled(String(modelData.id || ""), requested)
        }
        contentItem: Text { textFormat: Text.PlainText; text: check.text; color: Runtime.Theme.text; font.family: Runtime.Theme.fontUi; leftPadding: check.indicator.width + 8; verticalAlignment: Text.AlignVCenter; elide: Text.ElideRight }
    }
}
