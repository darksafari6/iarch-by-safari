// Copyright (C) 2026 Safari — GPL-3.0-or-later
// UNTESTED-LIVE: cached Wi-Fi and Linux network counters, sampled on demand.
import QtQuick
import Quickshell.Io
import "sample_validation.js" as Samples

QtObject {
    id: root
    property bool active: false
    property bool available: false
    property bool inFlight: false
    property bool draining: false
    property bool refreshPending: false
    property int requestId: 0
    property string helper: ""
    property string error: ""
    property var networks: []
    property string ssid: ""
    property string state: "unknown"
    property bool stateAvailable: false
    property bool countersAvailable: false
    property int signal: 0
    property real receivedPerSecond: 0
    property real transmittedPerSecond: 0
    property var previous: null
    property int interval: 5000
    function refresh() {
        if (active && draining) { refreshPending = true; return }
        if (active && helper && !inFlight && !reader.running) {
            refreshPending = false
            reader.command = ["python3", helper]
            requestId += 1
            inFlight = true
            timeout.restart()
            reader.running = true
        }
    }
    onActiveChanged: {
        if (active && !helper) { available = false; error = "Network helper is unavailable" }
        else if (active) refresh()
        else {
            draining = draining || inFlight || reader.running
            inFlight = false; refreshPending = false; timeout.stop(); reader.running = false
            available = false; stateAvailable = false; countersAvailable = false; state = "unknown"; previous = null; receivedPerSecond = 0; transmittedPerSecond = 0
        }
    }
    property Timer timer: Timer {
        interval: Math.max(1000, root.interval)
        repeat: true
        running: root.active
        onTriggered: root.refresh()
    }
    property Timer requestTimeout: Timer {
        id: timeout
        interval: 15000
        onTriggered: {
            if (!root.inFlight) return
            root.inFlight = false
            root.draining = true
            root.available = false; root.stateAvailable = false
            root.error = "Network reader timed out"
            reader.running = false
        }
    }
    property var process: Process {
        id: reader
        stdout: StdioCollector { id: output }
        onRunningChanged: {
            if (!running && root.inFlight) {
                let request = root.requestId
                Qt.callLater(function() {
                    if (reader.running || !root.inFlight || root.requestId !== request) return
                    root.inFlight = false; timeout.stop()
                    root.available = false; root.stateAvailable = false; root.countersAvailable = false; root.error = "Unable to start network reader"
                })
            }
        }
        onExited: function(exitCode, exitStatus) {
            if (root.draining) {
                root.draining = false
                if (root.active && root.refreshPending) Qt.callLater(root.refresh)
                return
            }
            if (!root.inFlight) return
            root.inFlight = false; timeout.stop()
            if (!root.active) return
            if (exitCode !== 0 || exitStatus !== 0) { root.available = false; root.stateAvailable = false; root.countersAvailable = false; root.error = "Network reader failed"; return }
            try {
                if (output.text.length > 1048576) throw new Error("sample too large")
                let value = JSON.parse(output.text)
                if (!Samples.network(value)) throw new Error("invalid sample")
                let rx = 0, tx = 0, elapsed = root.previous ? value.timestamp - root.previous.timestamp : 0
                if (elapsed > 0 && elapsed < 3600) {
                    for (let name of Object.keys(value.interfaces)) {
                        if (name === "lo" || !Object.prototype.hasOwnProperty.call(root.previous.interfaces, name)) continue
                        let current = value.interfaces[name], before = root.previous.interfaces[name]
                        rx += Math.max(0, current.rx - before.rx)
                        tx += Math.max(0, current.tx - before.tx)
                    }
                }
                root.receivedPerSecond = elapsed > 0 && elapsed < 3600 ? rx / elapsed : 0
                root.transmittedPerSecond = elapsed > 0 && elapsed < 3600 ? tx / elapsed : 0
                root.countersAvailable = value.counters_available === undefined ? Object.keys(value.interfaces).length > 0 : value.counters_available
                root.previous = root.countersAvailable ? value : null
                root.state = value.state || "unknown"
                root.stateAvailable = value.state_available === true
                root.networks = value.networks
                let current = value.networks.find(function(network) { return network.active })
                root.ssid = current ? current.ssid : ""
                root.signal = current ? current.signal : 0
                root.available = value.available === true
                root.error = value.error || ""
            } catch (e) { root.available = false; root.stateAvailable = false; root.countersAvailable = false; root.error = "Invalid network sample" }
        }
    }
}
