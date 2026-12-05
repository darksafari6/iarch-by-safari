// Copyright (C) 2026 Safari — GPL-3.0-or-later
// Pure task list; callers persist and validate all requested changes.
pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls
import "../runtime" as Runtime

ListView {
    id: root
    property var items: []
    signal toggled(string itemId, bool done)
    signal removeRequested(string itemId)
    model: items
    clip: true
    implicitWidth: 240
    implicitHeight: 160
    delegate: Item {
        id: row
        required property var modelData
        width: root.width
        height: Math.max(check.implicitHeight, removeButton.implicitHeight)
        // A row can be activated without a pointer. toggle() does what a click
        // does -- flips the control and emits clicked, so the handler above runs
        // and the accepted model, not the flip, decides what is shown.
        readonly property bool checked: check.checked
        function toggle() { check.toggle(); check.clicked() }
        CheckBox {
            id: check
            anchors.left: parent.left
            anchors.right: removeButton.left
            anchors.verticalCenter: parent.verticalCenter
            text: String(row.modelData.text || "")
            checked: row.modelData.done === true
            Accessible.name: text
            // Keep the accepted model visible until the asynchronous store
            // confirms a change. A failed request must not look successful.
            onClicked: {
                let requested = checked
                checked = Qt.binding(function() { return row.modelData.done === true })
                root.toggled(String(row.modelData.id || ""), requested)
            }
            contentItem: Text {
                textFormat: Text.PlainText; text: check.text; color: Runtime.Theme.text
                font.family: Runtime.Theme.fontUi; leftPadding: check.indicator.width + 8
                verticalAlignment: Text.AlignVCenter; elide: Text.ElideRight
            }
        }
        Button {
            id: removeButton
            anchors.right: parent.right
            anchors.verticalCenter: parent.verticalCenter
            text: "×"
            Accessible.name: "Remove " + String(row.modelData.text || "task")
            onClicked: root.removeRequested(String(row.modelData.id || ""))
            contentItem: Text {
                text: removeButton.text; color: Runtime.Theme.text; font.family: Runtime.Theme.fontUi
                horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
            }
            background: Rectangle {
                radius: Runtime.Theme.radiusSmall; color: Runtime.Theme.surface
                border.width: removeButton.activeFocus ? 2 : 1
                border.color: removeButton.activeFocus ? Runtime.Theme.accent : Runtime.Theme.outline
            }
        }
    }
}
