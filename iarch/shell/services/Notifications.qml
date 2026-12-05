// Copyright (C) 2026 Safari — GPL-3.0-or-later
// Optional notification server. Never load alongside another desktop server.
// Persistence helper receives bounded records over stdin. UNTESTED-LIVE.
import QtQuick
import Quickshell.Io
import Quickshell
import Quickshell.Services.Notifications
import "notification_groups.js" as Groups

QtObject {
    id: root
    property string helper: ""
    property bool available: false
    property string error: "Notification server ownership is unverified"
    property bool ownerBusy: false
    property int ownerRequest: 0
    property int historyRequest: 0
    property int writerRequest: 0
    property var queue: []
    property bool inFlight: false
    // Only a consumer that really provides action buttons/image rendering may opt in.
    property bool actionsVisible: false
    property bool imagesVisible: false
    property bool historyBusy: false
    property var history: []
    onActionsVisibleChanged: if (actionsVisible) { refreshHistory(); refreshOwner() }
    Component.onCompleted: if (actionsVisible) refreshHistory()
    readonly property var notifications: server.trackedNotifications.values
    readonly property var groups: Groups.group(Array.from(notifications))
    readonly property int count: notifications.length
    function isCritical(notification) { return notification && notification.urgency === NotificationUrgency.Critical }
    function invoke(notification, action) {
        if (!actionsVisible || Array.from(notifications).indexOf(notification) < 0 ||
            Array.from(notification.actions).indexOf(action) < 0) return false
        action.invoke()
        return true
    }
    // Validate against the live tracked model immediately before invocation;
    // saved history is never treated as an invokable object.
    function invokeById(notification, identifier) {
        if (!actionsVisible || typeof identifier !== "string" || identifier.length > 200 ||
                Array.from(notifications).indexOf(notification) < 0) return false
        let action = Array.from(notification.actions).find(function(item) { return item && item.identifier === identifier })
        return action ? invoke(notification, action) : false
    }
    function dismiss(notification) {
        if (Array.from(notifications).indexOf(notification) < 0) return false
        notification.dismiss()
        return true
    }
    function refreshOwner() {
        if (!helper || ownerBusy || ownerReader.running) return false
        ownerRequest += 1
        ownerBusy = true
        ownerTimeout.restart()
        ownerReader.command = ["python3", helper, "owner", "--pid", String(Quickshell.processId)]
        ownerReader.running = true
        return true
    }
    function refreshHistory() {
        if (!helper || historyBusy || historyReader.running) return false
        historyRequest += 1
        historyBusy = true
        historyTimeout.restart()
        historyReader.command = ["python3", helper, "read"]
        historyReader.running = true
        return true
    }
    signal received(var notification)
    function enqueue(notification) {
        if (!helper || notification.transient || notification.lastGeneration) return
        let urgency = notification.urgency === NotificationUrgency.Critical ? "critical" :
                      notification.urgency === NotificationUrgency.Low ? "low" : "normal"
        let actions = Array.from(notification.actions).slice(0, 20).map(function(action) {
            return {id: String(action.identifier).slice(0, 200), label: String(action.text).slice(0, 200)}
        }).filter(function(action) { return action.id.length > 0 && action.label.length > 0 })
        let item = {app: String(notification.appName || "").slice(0, 200),
                    summary: String(notification.summary || "").slice(0, 1000),
                    body: String(notification.body || "").slice(0, 4000),
                    urgency: urgency, timestamp: Date.now() / 1000,
                    image: String(notification.image || "").slice(0, 2048), actions: actions}
        if (queue.length >= 50) { error = "Notification history queue is full"; return }
        queue = queue.concat([item])
        drain()
    }
    function drain() {
        if (writer.running || inFlight || queue.length === 0 || !helper) return
        writerRequest += 1
        writer.command = ["python3", helper, "append"]
        writer.stdinEnabled = true
        inFlight = true
        writerTimeout.restart()
        writer.running = true
    }
    property var serverObject: NotificationServer {
        id: server
        bodyMarkupSupported: false
        bodyHyperlinksSupported: false
        persistenceSupported: true
        actionsSupported: root.actionsVisible
        imageSupported: root.imagesVisible
        onNotification: function(notification) {
            notification.tracked = true
            if (server.trackedNotifications.values.length > 200) server.trackedNotifications.values[0].dismiss()
            root.enqueue(notification)
            root.received(notification)
        }
    }
    property Timer initialOwnerProbe: Timer { interval: 500; running: true; onTriggered: root.refreshOwner() }
    property Timer ownerTimeout: Timer {
        interval: 15000
        onTriggered: {
            if (!root.ownerBusy) return
            root.ownerBusy = false; root.available = false; root.error = "Notification ownership probe timed out"
            ownerReader.running = false
        }
    }
    property Timer historyTimeout: Timer {
        interval: 15000
        onTriggered: {
            if (!root.historyBusy) return
            root.historyBusy = false; root.error = "Notification history read timed out"
            historyReader.running = false
        }
    }
    property Timer writerTimeout: Timer {
        interval: 15000
        onTriggered: {
            if (!root.inFlight) return
            root.inFlight = false; root.error = "Notification history write timed out; it may have been saved"
            root.queue = root.queue.slice(1)
            writer.running = false
            Qt.callLater(root.drain)
        }
    }
    property var ownerProbe: Process {
        id: ownerReader
        stdout: StdioCollector { id: ownerOutput }
        onRunningChanged: if (!running && root.ownerBusy) {
            let request = root.ownerRequest
            Qt.callLater(function() {
                if (ownerReader.running || !root.ownerBusy || request !== root.ownerRequest) return
                root.ownerTimeout.stop(); root.ownerBusy = false; root.available = false
                root.error = "Notification ownership probe unavailable"
            })
        }
        onExited: function(exitCode, exitStatus) {
            if (!root.ownerBusy) return
            root.ownerTimeout.stop(); root.ownerBusy = false
            try {
                if (exitCode !== 0 || exitStatus !== 0 || ownerOutput.text.length > 4096) throw new Error("failed")
                let data = JSON.parse(ownerOutput.text)
                if (typeof data.available !== "boolean" || typeof data.error !== "string") throw new Error("invalid")
                root.available = data.available; root.error = data.error.slice(0, 500)
            } catch (e) { root.available = false; root.error = "Notification ownership probe failed" }
        }
    }
    property var historyReaderProcess: Process {
        id: historyReader
        stdout: StdioCollector { id: historyOutput }
        onRunningChanged: if (!running && root.historyBusy) {
            let request = root.historyRequest
            Qt.callLater(function() {
                if (historyReader.running || !root.historyBusy || request !== root.historyRequest) return
                root.historyTimeout.stop(); root.historyBusy = false; root.error = "Notification history unavailable"
            })
        }
        onExited: function(exitCode, exitStatus) {
            if (!root.historyBusy) return
            root.historyTimeout.stop(); root.historyBusy = false
            if (exitCode !== 0 || exitStatus !== 0) { root.error = "Notification history read failed"; return }
            try {
                if (historyOutput.text.length > 2097152) throw new Error("response too large")
                let data = JSON.parse(historyOutput.text)
                if (!data || data.schema_version !== 1 || !Array.isArray(data.items) || data.items.length > 200) throw new Error("invalid history")
                root.history = data.items
            } catch (e) { root.error = "Invalid notification history" }
        }
    }
    property var historyWriter: Process {
        id: writer
        stdinEnabled: true
        stdout: StdioCollector { }
        stderr: StdioCollector { id: errors }
        onRunningChanged: if (!running && root.inFlight) {
            let request = root.writerRequest
            Qt.callLater(function() {
                // A successful process can signal running=false before exited.
                if (writer.running || !root.inFlight || request !== root.writerRequest) return
                root.writerTimeout.stop(); root.inFlight = false
                root.error = "Notification history helper unavailable"
                root.queue = root.queue.slice(1)
                Qt.callLater(root.drain)
            })
        }
        onStarted: {
            write(JSON.stringify(root.queue[0]))
            stdinEnabled = false
        }
        onExited: function(exitCode, exitStatus) {
            if (!root.inFlight) return
            root.writerTimeout.stop(); root.inFlight = false
            if (exitCode !== 0 || exitStatus !== 0) root.error = "Notification history: " + errors.text.slice(0, 300)
            else if (root.actionsVisible && !root.historyBusy) Qt.callLater(root.refreshHistory)
            root.queue = root.queue.slice(1)
            Qt.callLater(root.drain)
        }
    }
}
