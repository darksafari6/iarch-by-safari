// Copyright (C) 2026 Safari — GPL-3.0-or-later
// Explicit input-device requests and idle status; no automatic device changes.
// UNTESTED-LIVE: compositor support and returned device names vary.
pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls
import "../components" as C
import "../runtime" as Runtime

Column {
    id: root
    property var input: null
    property var idle: null
    property string selectedDevice: ""
    spacing: Runtime.Theme.spacingSmall

    Text {
        width: root.width
        text: root.idle && root.idle.available ? (root.idle.idle ? "Session idle" : "Session active") : "Idle status unavailable"
        color: Runtime.Theme.text; font.family: Runtime.Theme.fontUi
        textFormat: Text.PlainText; wrapMode: Text.Wrap
    }
    ComboBox {
        id: devices
        width: Math.min(root.width, 300)
        model: root.input && root.input.available ? root.input.pointers : []
        enabled: !!root.input && root.input.available && !root.input.busy && count > 0
        Accessible.name: "Input device"
        onCurrentTextChanged: root.selectedDevice = currentText
    }
    Flow {
        width: root.width
        spacing: Runtime.Theme.spacingSmall
        C.PillButton {
            text: "Refresh devices"
            enabled: !!root.input && !root.input.busy
            onClicked: root.input.refresh()
        }
        C.PillButton {
            text: "Enable device"
            enabled: devices.enabled && root.selectedDevice.length > 0
            onClicked: root.input.setDevice(root.selectedDevice, true)
        }
        C.PillButton {
            text: "Disable device"
            enabled: devices.enabled && root.selectedDevice.length > 0
            onClicked: { confirmDisable.deviceName = root.selectedDevice; confirmDisable.open() }
        }
    }
    Flow {
        width: root.width
        spacing: Runtime.Theme.spacingSmall
        C.PillButton {
            text: "Disable pointer acceleration"
            enabled: !!root.input && root.input.available && !root.input.busy
            onClicked: { confirmRaw.requested = true; confirmRaw.open() }
        }
        C.PillButton {
            text: "Allow pointer acceleration"
            enabled: !!root.input && root.input.available && !root.input.busy
            onClicked: { confirmRaw.requested = false; confirmRaw.open() }
        }
    }
    Dialog {
        id: confirmRaw
        property bool requested: false
        title: "Change global pointer input?"
        modal: true
        standardButtons: Dialog.Yes | Dialog.Cancel
        onAccepted: if (root.input && root.input.available && !root.input.busy) root.input.setRaw(requested)
        contentItem: Text {
            text: "This requests " + (confirmRaw.requested ? "disabling" : "allowing") + " pointer acceleration globally. The compositor may not confirm the change, and it may be reset on reload."
            textFormat: Text.PlainText; color: Runtime.Theme.text; font.family: Runtime.Theme.fontUi; wrapMode: Text.Wrap
            implicitWidth: 300
        }
    }
    Dialog {
        id: confirmDisable
        property string deviceName: ""
        title: "Disable input device?"
        modal: true
        standardButtons: Dialog.Yes | Dialog.Cancel
        onAccepted: if (root.input && root.input.available && !root.input.busy) root.input.setDevice(deviceName, false)
        contentItem: Text {
            text: "Disable " + confirmDisable.deviceName + "? You may need a keyboard or another pointer to restore it."
            textFormat: Text.PlainText; color: Runtime.Theme.text; font.family: Runtime.Theme.fontUi; wrapMode: Text.Wrap
            implicitWidth: 300
        }
    }
    Text {
        width: root.width
        text: root.input && root.input.error ? root.input.error : "Device changes are requests; compositor state may differ. Disabling a pointer may require a keyboard to restore it."
        color: root.input && root.input.error ? Runtime.Theme.error : Runtime.Theme.secondary
        font.family: Runtime.Theme.fontUi; textFormat: Text.PlainText; wrapMode: Text.Wrap
    }
}
