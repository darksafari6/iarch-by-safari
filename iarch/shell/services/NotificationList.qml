// Copyright (C) 2026 Safari — GPL-3.0-or-later
// Pure QtQuick view of live notification objects supplied by the adapter.
// Emits only user-requested actions; history is not invoked. UNTESTED-LIVE.
pragma ComponentBehavior: Bound
import QtQuick
import "../components" as C
import "../runtime" as Runtime

Column {
    id: root
    property var service: null
    spacing: Runtime.Theme.spacingMedium
    Text {
        text: root.service && root.service.available ? "Notifications" : "Notifications unavailable"
        color: Runtime.Theme.text; font.family: Runtime.Theme.fontUi
    }
    Repeater {
        model: root.service && root.service.available ? Array.from(root.service.notifications).slice(-50) : []
        C.NotificationCard {
            id: card
            required property var modelData
            width: root.width
            title: String(modelData.summary || "")
            body: String(modelData.body || "")
            urgent: root.service ? root.service.isCritical(modelData) : false
            imageSource: String(modelData.image || "")
            actions: modelData.actions ? Array.from(modelData.actions) : []
            onDismissed: if (root.service) root.service.dismiss(modelData)
            onActionRequested: function(identifier) { if (root.service) root.service.invokeById(modelData, identifier) }
        }
    }
}
