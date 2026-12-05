// Copyright (C) 2026 Safari — GPL-3.0-or-later
// UNTESTED-LIVE: two-phase IPC prevents a timed-out validation applying later.
import QtQuick
import Quickshell.Io

QtObject {
    id: root
    property string helper: ""
    property var runtime: null
    property var startup: null
    property var surfaceHost: null
    property int sequence: 0
    property string token: ""
    property string requestedId: ""
    property string state: "idle"
    property string error: ""
    property var candidate: null
    property bool immediate: false
    property bool commitWhenReady: false
    // A timed-out child must finish before another request reuses the Process.
    // Otherwise its late exit could be mistaken for the next request's result.
    property bool draining: false

    function prepare(themeId, noTransition) {
        if (!helper || !runtime || state === "pending" || draining || worker.running || !/^[a-z][a-z0-9]*(-[a-z0-9]+)*$/.test(themeId) || themeId.length > 120)
            return "rejected"
        sequence = (sequence % 1000000000) + 1
        token = String(sequence)
        requestedId = themeId
        candidate = null
        error = ""
        state = "pending"
        immediate = noTransition
        commitWhenReady = false
        worker.command = ["python3", helper, themeId]
        requestTimeout.restart()
        worker.running = true
        return "pending:" + token
    }
    // Queues a fresh validation of the last accepted pack; failure preserves it.
    function reload() {
        if (!runtime || !runtime.ready) return false
        let result = prepare(runtime.activeId, false)
        if (!result.startsWith("pending:")) return false
        commitWhenReady = true
        return true
    }
    function query(requestToken) {
        return requestToken === token ? state : "unknown"
    }
    function commit(requestToken) {
        if (requestToken !== token || state !== "ready" || !candidate) return false
        let bundle = candidate
        candidate = null
        state = "consumed"
        let accepted = runtime.acceptBundle(bundle, immediate)
        error = accepted ? "" : (runtime.error || "Theme commit failed")
        return accepted
    }
    property Timer timeout: Timer {
        id: requestTimeout
        interval: 10000
        onTriggered: {
            if (root.state !== "pending") return
            root.state = "failed"
            root.error = "Theme validation timed out; the previous theme was retained"
            root.commitWhenReady = false
            root.draining = true
            worker.running = false
        }
    }
    property var process: Process {
        id: worker
        stdout: StdioCollector { id: output }
        stderr: StdioCollector { id: errorOutput }
        onRunningChanged: {
            // A normal exit may clear running before emitting exited. Delay the
            // FailedToStart verdict so a client cannot observe a false failure.
            if (!running && root.state === "pending") {
                let requestToken = root.token
                Qt.callLater(function() {
                    if (!worker.running && root.state === "pending" && root.token === requestToken) {
                        requestTimeout.stop(); root.state = "failed"; root.commitWhenReady = false
                        root.error = "Theme validation helper unavailable; the previous theme was retained"
                    }
                })
            }
        }
        onExited: function(exitCode, exitStatus) {
            if (root.draining) { root.draining = false; return }
            if (root.state !== "pending") return
            requestTimeout.stop()
            if (exitCode !== 0 || exitStatus !== 0) {
                root.state = "failed"
                root.error = errorOutput.text.slice(0, 500) || "Theme validation failed; the previous theme was retained"
                return
            }
            try {
                if (output.text.length > 1048576) throw new Error("response too large")
                let bundle = JSON.parse(output.text)
                if (!root.runtime.validBundle(bundle) || bundle.theme.id !== root.requestedId) {
                    root.state = "failed"
                    root.error = "Invalid theme response; the previous theme was retained"
                    return
                }
                root.candidate = bundle
                root.state = "ready"
                if (root.commitWhenReady) {
                    root.commitWhenReady = false
                    if (!root.commit(root.token)) root.state = "failed"
                }
            } catch (e) { root.state = "failed"; root.error = "Invalid theme response; the previous theme was retained" }
        }
    }
    property var ipc: IpcHandler {
        target: "iarch.theme"
        function apply(themeId: string): string { return root.prepare(themeId, false) }
        function applyImmediate(themeId: string): string { return root.prepare(themeId, true) }
        function status(requestToken: string): string { return root.query(requestToken) }
        function commit(requestToken: string): bool { return root.commit(requestToken) }
        // Transport readiness is deliberately separate from theme readiness:
        // a coordinated apply can start before the new selection is published.
        function hello(): bool { return root.runtime !== null && root.helper !== "" }
        // Reachability alone does not imply the selected pack has loaded.
        function ping(): bool { return root.runtime !== null && root.runtime.ready && root.helper !== "" }
        function current(): string { return root.runtime && root.runtime.ready ? root.runtime.activeId : "" }
        function lastError(): string {
            return root.error || (root.runtime && root.runtime.error) || (root.startup && root.startup.error) || ""
        }
        // A backing window is not proof of a displayed compositor frame, but
        // a mapped startup bar is stronger than theme acceptance alone.
        function sessionReady(): bool { return root.runtime !== null && root.runtime.ready && root.helper !== "" && root.surfaceHost !== null && root.surfaceHost.mapped("bar") }
        // Returns whether a reload was queued; status remains observable by IPC.
        function reload(): bool { return root.reload() }
    }
}
