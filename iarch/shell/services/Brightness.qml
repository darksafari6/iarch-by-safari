// Copyright (C) 2026 Safari — GPL-3.0-or-later
// brightnessctl 0.5.1 machine-readable adapter. UNTESTED-LIVE.
import QtQuick
import Quickshell.Io
import "brightness.js" as Parser

QtObject {
    id: root
    property bool active: false
    property bool available: false
    property string error: ""
    property int percent: 0
    property real maximum: 0
    property bool readPending: false
    property bool writePending: false
    property int readGeneration: 0
    property int writeGeneration: 0
    property int interval: 5000
    function refresh() {
        if (!active || readPending || reader.running) return
        readGeneration += 1
        readPending = true
        readTimeout.restart()
        reader.running = true
    }
    function setPercent(value) {
        if (!active || !available || writePending || writer.running || typeof value !== "number" ||
                !Number.isInteger(value) || value < 1 || value > 100) return false
        writeGeneration += 1
        writePending = true
        writeTimeout.restart()
        writer.command = ["brightnessctl", "--class=backlight", "set", String(Math.max(1, Math.round(maximum * value / 100)))]
        writer.running = true
        return true
    }
    onActiveChanged: {
        if (active) refresh()
        else { readPending = false; writePending = false; readTimeout.stop(); writeTimeout.stop(); reader.running = false; writer.running = false; available = false }
    }
    property Timer readTimeout: Timer {
        interval: 10000
        onTriggered: { if (root.readPending) { root.readPending = false; root.available = false; root.error = "Brightness read timed out"; reader.running = false } }
    }
    property Timer writeTimeout: Timer {
        interval: 10000
        onTriggered: { if (root.writePending) { root.writePending = false; root.error = "Brightness change timed out; it may have taken effect"; writer.running = false } }
    }
    property Timer timer: Timer { interval: Math.max(1000, root.interval); repeat: true; running: root.active; onTriggered: root.refresh() }
    property var readProcess: Process {
        id: reader
        command: ["brightnessctl", "--class=backlight", "--machine-readable", "info"]
        stdout: StdioCollector { id: output }
        onRunningChanged: if (!running && root.readPending) {
            let generation = root.readGeneration
            Qt.callLater(function() {
                if (reader.running || !root.readPending || generation !== root.readGeneration) return
                root.readTimeout.stop(); root.readPending = false; root.available = false; root.error = "Brightness tool unavailable"
            })
        }
        onExited: function(exitCode, exitStatus) {
            if (!root.readPending || !root.active) return
            root.readTimeout.stop(); root.readPending = false
            let value = exitCode === 0 && exitStatus === 0 ? Parser.parse(output.text) : null
            if (!value) { root.available = false; root.error = "Unable to read brightness"; return }
            root.percent = value.percent
            root.maximum = value.maximum
            root.available = true
            root.error = ""
        }
    }
    property var writeProcess: Process {
        id: writer
        onRunningChanged: if (!running && root.writePending) {
            let generation = root.writeGeneration
            Qt.callLater(function() {
                if (writer.running || !root.writePending || generation !== root.writeGeneration) return
                root.writeTimeout.stop(); root.writePending = false; root.error = "Brightness tool unavailable"
            })
        }
        onExited: function(exitCode, exitStatus) {
            if (!root.writePending || !root.active) return
            root.writeTimeout.stop(); root.writePending = false
            if (exitCode !== 0 || exitStatus !== 0) { root.error = "Brightness change failed"; return }
            root.refresh()
        }
    }
}
