// Copyright (C) 2026 Safari — GPL-3.0-or-later
// Serialized local application search and explicit activation. The helper
// receives bounded JSON over stdin, never a shell command. UNTESTED-LIVE.
import QtQuick
import Quickshell.Io

QtObject {
    id: root
    property bool active: false
    property string helper: ""
    property string query: ""
    property bool available: false
    property bool busy: false
    property string error: ""
    property var results: []
    property var pending: ({})
    property bool refreshPending: false
    property int requestId: 0
    signal launched(string id)
    function search(value) {
        if (!active || typeof value !== "string" || value.length > 128) return false
        query = value
        refreshPending = true
        debounce.restart()
        return true
    }
    function refresh() {
        if (!active || !refreshPending || busy || worker.running || !helper) return false
        refreshPending = false
        return request({action: "desktop-search", query: query})
    }
    function request(value) {
        if (!active || !helper || busy || worker.running) return false
        pending = value
        requestId += 1
        busy = true
        timeout.restart()
        worker.command = ["python3", helper]
        worker.stdinEnabled = true
        worker.running = true
        return true
    }
    function launch(id) {
        if (typeof id !== "string" || !results.some(function(item) { return item.id === id })) return false
        return request({action: "desktop-launch", id: id})
    }
    function resume() {
        if (active && refreshPending) Qt.callLater(root.refresh)
    }
    onActiveChanged: {
        if (active) search(query)
        else { debounce.stop(); refreshPending = false; results = []; available = false }
    }
    property Timer debounce: Timer { interval: 180; onTriggered: root.refresh() }
    property Timer timeout: Timer {
        interval: 15000
        onTriggered: {
            if (!root.busy) return
            root.busy = false; root.available = false; root.error = "Launcher helper timed out"
            worker.running = false
            root.resume()
        }
    }
    property var process: Process {
        id: worker
        stdout: StdioCollector { id: output }
        stderr: StdioCollector { id: errors }
        onStarted: { write(JSON.stringify(root.pending)); stdinEnabled = false }
        onRunningChanged: if (!running) {
            if (!root.busy) { root.resume(); return }
            let id = root.requestId
            Qt.callLater(function() {
                if (worker.running || !root.busy || root.requestId !== id) return
                timeout.stop(); root.busy = false; root.available = false
                root.error = "Launcher helper could not start"
                root.resume()
            })
        }
        onExited: function(exitCode, exitStatus) {
            if (!root.busy) return
            timeout.stop(); root.busy = false
            if (exitCode !== 0 || exitStatus !== 0) {
                root.available = false; root.error = errors.text.slice(0, 500) || "Launcher helper failed"
                root.resume(); return
            }
            try {
                if (output.text.length > 1048576) throw new Error("response too large")
                let data = JSON.parse(output.text)
                if (root.pending.action === "desktop-search") {
                    if (!data || !Array.isArray(data.results) || data.results.length > 100 ||
                        !data.results.every(function(item) { return item && typeof item.id === "string" && item.id.length <= 250 && typeof item.name === "string" && item.name.length <= 200 })) throw new Error("invalid results")
                    if (root.active && root.pending.query === root.query) {
                        root.results = data.results; root.available = true; root.error = ""
                    }
                } else if (root.pending.action === "desktop-launch") {
                    if (!data || data.requested !== true || data.id !== root.pending.id) throw new Error("invalid activation")
                    root.error = ""; root.launched(data.id)
                }
            } catch (e) { root.available = false; root.error = "Invalid launcher response" }
            root.resume()
        }
    }
}
