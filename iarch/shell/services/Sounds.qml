// Copyright (C) 2026 Safari — GPL-3.0-or-later
// Only validated event IDs are accepted. A true return means queued, not played.
// UNTESTED-LIVE.
import QtQuick
import Quickshell.Io

QtObject {
    id: root
    property string helper: ""
    property string themeId: ""
    property bool available: helper !== "" && themeId !== ""
    property string error: ""
    property bool busy: false
    property bool draining: false
    property int requestId: 0
    signal finished(bool played)
    function play(event) {
        if (!available || busy || draining || process.running || ["notification", "volume", "switch"].indexOf(event) < 0) return false
        requestId += 1
        busy = true
        error = ""
        process.command = ["python3", helper, themeId, event]
        timeout.restart()
        process.running = true
        return true
    }
    property Timer requestTimeout: Timer {
        id: timeout
        interval: 20000
        onTriggered: {
            if (!root.busy) return
            root.busy = false; root.draining = true
            root.error = "Sound helper timed out"
            process.running = false
            root.finished(false)
        }
    }
    property var processObject: Process {
        id: process
        stdout: StdioCollector { id: output }
        stderr: StdioCollector { id: errors }
        // Quickshell may report running=false before exited; defer the failed-to-
        // start check so a normal exit emits exactly one completion signal.
        onRunningChanged: if (!running && root.busy) {
            let request = root.requestId
            Qt.callLater(function() {
                if (!process.running && root.busy && root.requestId === request) {
                    timeout.stop(); root.busy = false; root.error = "Sound helper unavailable"; root.finished(false)
                }
            })
        }
        onExited: function(exitCode, exitStatus) {
            if (root.draining) { root.draining = false; return }
            if (!root.busy) return
            timeout.stop()
            root.busy = false
            if (exitCode !== 0 || exitStatus !== 0) { root.error = errors.text.slice(0, 500); root.finished(false); return }
            try {
                let result = JSON.parse(output.text)
                if (typeof result.played !== "boolean") throw new Error("invalid response")
                root.error = ""
                root.finished(result.played)
            } catch (e) { root.error = "Invalid sound response"; root.finished(false) }
        }
    }
    property var ipc: IpcHandler {
        target: "iarch.sound"
        function play(event: string): bool { return root.play(event) }
    }
}
