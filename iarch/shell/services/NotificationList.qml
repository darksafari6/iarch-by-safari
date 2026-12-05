// Copyright (C) 2026 Safari — GPL-3.0-or-later
// Pure QtQuick view of live notification objects supplied by the adapter.
// Emits only user-requested actions; history is not invoked. UNTESTED-LIVE.
pragma ComponentBehavior: Bound
import QtQuick
import "../components" as C
import "../runtime" as Runtime
import "notification_groups.js" as Groups

Column {
    id: root
    property var service: null
    spacing: Runtime.Theme.spacingMedium
    Text {
        text: root.service && root.service.available ? "Notifications" : "Notifications unavailable"
        color: Runtime.Theme.text; font.family: Runtime.Theme.fontUi
    }
    Repeater {
        model: root.service && root.service.available ? Groups.group(Array.from(root.service.notifications).slice(-50)) : []
        Column {
            id: group
            required property var modelData
            width: root.width
            spacing: Runtime.Theme.spacingSmall
            Text {
                width: parent.width
                text: String(group.modelData.app || "Notifications").slice(0, 200)
                textFormat: Text.PlainText; color: Runtime.Theme.secondary
                font.family: Runtime.Theme.fontUi; elide: Text.ElideRight
            }
            Repeater {
                model: group.modelData.items.slice(-50)
                C.NotificationCard {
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
    }
    Text {
        visible: !!root.service && root.service.history && root.service.history.length > 0
        height: visible ? implicitHeight : 0
        text: "Recent history (read only)"
        textFormat: Text.PlainText; color: Runtime.Theme.secondary; font.family: Runtime.Theme.fontUi
    }
    Repeater {
        model: root.service && root.service.history ? root.service.history.slice(-15).reverse() : []
        Column {
            id: historyRow
            required property var modelData
            width: root.width
            spacing: Runtime.Theme.spacingSmall
            Text {
                width: parent.width
                text: String(historyRow.modelData.app || "Notification").slice(0, 200) + " — " + String(historyRow.modelData.summary || "").slice(0, 1000)
                textFormat: Text.PlainText; color: Runtime.Theme.text; font.family: Runtime.Theme.fontUi; elide: Text.ElideRight
            }
            Text {
                width: parent.width
                text: String(historyRow.modelData.body || "").slice(0, 4000)
                textFormat: Text.PlainText; color: Runtime.Theme.secondary; font.family: Runtime.Theme.fontUi; wrapMode: Text.Wrap
                maximumLineCount: 3; elide: Text.ElideRight
            }
        }
    }
}
