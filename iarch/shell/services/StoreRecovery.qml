// Copyright (C) 2026 Safari — GPL-3.0-or-later
// Explicit, confirmed recovery of a caller-supplied local store.
// The adapter verifies corruption and preserves the old file. UNTESTED-LIVE.
pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls as Controls
import "../components" as C
import "../runtime" as Runtime

Column {
    id: root
    property var store: null
    property string label: "Store"
    property string backupPath: ""
    spacing: Runtime.Theme.spacingSmall
    Connections {
        target: root.store
        ignoreUnknownSignals: true
        function onRecovered(path) { root.backupPath = path }
    }
    C.PillButton {
        text: "Recover " + root.label.toLowerCase()
        visible: !!root.store && !root.store.available && root.store.error !== ""
        height: visible ? implicitHeight : 0
        enabled: visible && !root.store.busy && !root.store.draining
        onClicked: confirmation.open()
    }
    C.Dialog {
        id: confirmation
        title: "Recover " + root.label.toLowerCase() + "?"
        standardButtons: Controls.Dialog.Yes | Controls.Dialog.Cancel
        onAccepted: if (root.store && !root.store.busy && !root.store.draining) root.store.recover()
        contentItem: Text {
            text: "A corrupt file will be preserved as a backup with its existing permissions before empty state is created. Valid or unsafe files are not reset."
            textFormat: Text.PlainText; color: Runtime.Theme.text; font.family: Runtime.Theme.fontUi
            wrapMode: Text.Wrap; implicitWidth: 300
        }
    }
    Text {
        width: root.width
        visible: root.backupPath !== ""
        height: visible ? implicitHeight : 0
        text: "Previous " + root.label.toLowerCase() + " data saved at: " + root.backupPath
        textFormat: Text.PlainText; color: Runtime.Theme.secondary; font.family: Runtime.Theme.fontUi; wrapMode: Text.Wrap
    }
    Text {
        width: root.width
        visible: !!root.store && root.store.error !== ""
        height: visible ? implicitHeight : 0
        text: root.store ? root.store.error : ""
        textFormat: Text.PlainText; color: Runtime.Theme.error; font.family: Runtime.Theme.fontUi; wrapMode: Text.Wrap
    }
}
