// Copyright (C) 2026 Safari — GPL-3.0-or-later
// Load selected dynamic pack once, without racing an explicit IPC request.
// UNTESTED-LIVE.
import QtQuick
import Quickshell.Io
import "preview_layout.js" as PreviewLayout

QtObject {
    id: root
    property string helper: ""
    // The bundled reference pack is for an isolated preview only.
    property bool referencePreview: false
    property var runtime: null
    property var bridge: null
    property string error: ""
    property bool pending: helper !== ""
    property Timer timeout: Timer {
        interval: 10000
        running: root.pending
        onTriggered: {
            if (!root.pending) return
            root.pending = false; root.error = "Selected theme reader timed out"
            reader.running = false
        }
    }
    property var process: Process {
        id: reader
        command: root.referencePreview ? ["python3", root.helper, "--reference-preview"] : ["python3", root.helper]
        running: root.helper !== ""
        stdout: StdioCollector { id: output }
        stderr: StdioCollector { id: errors }
        onRunningChanged: if (!running && root.pending) Qt.callLater(function() {
            if (!reader.running && root.pending) {
                root.pending = false; root.timeout.stop(); root.error = "Selected theme reader did not start"
            }
        })
        onExited: function(exitCode, exitStatus) {
            if (!root.pending) return
            root.pending = false; root.timeout.stop()
            if (!root.runtime || !root.bridge || root.runtime.ready || root.bridge.state !== "idle") return
            if (exitCode !== 0 || exitStatus !== 0) { root.error = errors.text.slice(0, 500) || "Selected theme reader failed"; return }
            try {
                if (output.text.length > 1048576) throw new Error("response too large")
                let bundle = JSON.parse(output.text)
                // This is an isolated, non-exclusive preview only. Never alter
                // a selected session pack or persist the preview layout.
                if (root.referencePreview) bundle = PreviewLayout.withPreviewPanes(bundle)
                if (!root.runtime.acceptBundle(bundle, true)) root.error = root.runtime.error
                else root.error = ""
            } catch (e) { root.error = "Invalid selected theme response" }
        }
    }
}
