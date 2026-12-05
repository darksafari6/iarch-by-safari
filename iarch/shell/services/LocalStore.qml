// Copyright (C) 2026 Safari — GPL-3.0-or-later
// One serialized helper operation, JSON through stdin, never a shell string.
// UNTESTED-LIVE.
import QtQuick
import Quickshell.Io

QtObject {
    id: root
    property bool active: false
    property string helper: ""
    property string kind: ""
    property bool available: false
    property string error: ""
    property bool busy: false
    property bool draining: false
    property int requestId: 0
    property bool refreshPending: false
    property var data: ({})
    property var pending: ({})
    signal updated()
    signal recovered(string backupPath)
    // Explicit user action only; the helper preserves the corrupt file first.
    function recover() { return request({action: "recover"}) }
    function request(value) {
        if (!helper || busy || draining || process.running || !value || typeof value !== "object") return false
        pending = value
        requestId += 1
        busy = true
        requestTimeout.restart()
        process.command = ["python3", helper, kind]
        process.stdinEnabled = true
        process.running = true
        return true
    }
    function refresh() {
        if (!active) { refreshPending = false; return }
        if (busy || draining || process.running) { refreshPending = true; return }
        refreshPending = false
        request({action: "read"})
    }
    function resumeRefresh() {
        if (!refreshPending) return
        Qt.callLater(function() {
            if (root.refreshPending && root.active && !root.busy && !root.draining && !process.running) root.refresh()
        })
    }
    onActiveChanged: refresh()
    property Timer requestTimeout: Timer {
        interval: 15000
        onTriggered: {
            if (!root.busy) return
            root.busy = false; root.draining = true; root.available = false
            root.refreshPending = root.active
            root.error = "Store helper timed out; a requested change may still have taken effect"
            process.running = false
            root.resumeRefresh()
        }
    }
    property var child: Process {
        id: process
        stdinEnabled: true
        stdout: StdioCollector { id: output }
        stderr: StdioCollector { id: errors }
        onRunningChanged: if (!running && root.busy) {
            let request = root.requestId
            Qt.callLater(function() {
                if (process.running || !root.busy || root.requestId !== request) return
                root.requestTimeout.stop(); root.busy = false; root.available = false
                root.error = "Store helper unavailable"
                root.resumeRefresh()
            })
        }
        onStarted: { write(JSON.stringify(root.pending)); stdinEnabled = false }
        onExited: function(exitCode, exitStatus) {
            if (root.draining) { root.draining = false; root.resumeRefresh(); return }
            if (!root.busy) return
            root.requestTimeout.stop(); root.busy = false
            if (exitCode !== 0 || exitStatus !== 0) { root.available = false; root.error = errors.text.slice(0, 500) || "Store helper failed"; root.resumeRefresh(); return }
            try {
                if (output.text.length > 1048576) throw new Error("response too large")
                let value = JSON.parse(output.text)
                if (!value || typeof value !== "object" || Array.isArray(value)) throw new Error("invalid response")
                let backup = ""
                if (root.pending.action === "recover") {
                    if (typeof value.backup !== "string" || !value.backup.startsWith("/") ||
                            !value.data || typeof value.data !== "object" || Array.isArray(value.data)) throw new Error("invalid recovery response")
                    backup = value.backup
                    value = value.data
                }
                root.data = value
                root.available = true
                root.error = ""
                root.updated()
                if (backup) root.recovered(backup)
            } catch (e) { root.available = false; root.error = "Invalid store response" }
            root.resumeRefresh()
        }
    }
}
