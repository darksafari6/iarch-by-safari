// Copyright (C) 2026 Safari — GPL-3.0-or-later
// Pure view of service availability; adapters own their state and errors.
// Inputs: the currently visible surface's service map. Output: no actions.
pragma ComponentBehavior: Bound
import QtQuick
import "../runtime" as Runtime

Column {
    id: root
    property var services: ({})
    spacing: Runtime.Theme.spacingSmall
    readonly property var checks: [
        {name: "Network", service: services.network},
        {name: "Audio", service: services.audio},
        {name: "Media", service: services.media},
        {name: "Statistics", service: services.stats},
        {name: "Brightness", service: services.brightness},
        {name: "Bluetooth", service: services.bluetooth},
        {name: "Keyboard", service: services.keyboard},
        {name: "Night light", service: services.nightLight}
    ]
    Repeater {
        model: root.checks
        Text {
            required property var modelData
            readonly property var service: modelData.service || null
            readonly property string detail: service && typeof service.error === "string" ? service.error : ""
            width: root.width
            visible: detail.length > 0
            height: visible ? implicitHeight : 0
            text: modelData.name + ": " + detail.slice(0, 500)
            textFormat: Text.PlainText
            color: Runtime.Theme.secondary
            font.family: Runtime.Theme.fontUi
            wrapMode: Text.Wrap
        }
    }
}
