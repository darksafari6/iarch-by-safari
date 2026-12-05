// Copyright (C) 2026 Safari — GPL-3.0-or-later
// Fake process signal ordering: no real notification bus or audio is used.
import QtQuick
import "../../iarch/shell/services" as Services

Item {
    id: root
    property int completions: 0
    property bool played: false
    property var sounds: Services.Sounds {
        id: soundAdapter
        helper: "/fake/sound"
        themeId: "example"
        onFinished: function(ok) { root.completions++; root.played = ok }
    }
    property var notifications: Services.Notifications { id: notificationAdapter; helper: "/fake/history" }
    property int actionCount: 0
    property int dismissCount: 0
    property var fakeAction: QtObject { id: action; property string identifier: "open"; property string text: "Open"; function invoke() { root.actionCount++ } }
    property var fakeNotification: QtObject { property var actions: [action]; function dismiss() { root.dismissCount++ } }
    property int captureCount: 0
    property int recordingCount: 0
    property bool captured: false
    property bool recorded: false
    property var startupRuntime: QtObject { property bool ready: false; property string error: ""; function acceptBundle(bundle, immediate) { ready = true; return true } }
    property var startupBridge: QtObject { property string state: "idle" }
    property var startup: Services.StartupTheme { helper: "/fake/projection"; runtime: root.startupRuntime; bridge: root.startupBridge }
    property var spectrum: Services.Visualizer { id: spectrumAdapter; configPath: "/fake/cava.ini" }
    property var brightness: Services.Brightness { id: brightnessAdapter }
    property int keyboardCompletions: 0
    property bool keyboardSuccess: false
    property var keyboard: Services.Keyboard {
        id: keyboardAdapter
        onSwitchFinished: function(success) { root.keyboardCompletions++; root.keyboardSuccess = success }
    }
    property var store: Services.LocalStore { id: storeAdapter; helper: "/fake/store"; kind: "todo" }
    property var queuedStore: Services.LocalStore { id: refreshingStore; helper: "/fake/store"; kind: "todo" }
    property var input: Services.InputToggles { id: inputAdapter; helper: "/fake/input" }
    property var night: Services.NightLight { id: nightAdapter; helper: "/fake/night" }
    property var screenshot: Services.Screenshot {
        id: screenshotAdapter; helper: "/fake/capture"
        onCompleted: function(ok, path) { root.captureCount++; root.captured = ok && path === "/tmp/capture.png" }
    }
    property var recorder: Services.Recorder {
        id: recorderAdapter; helper: "/fake/recorder"
        onCompleted: function(ok, path) { root.recordingCount++; root.recorded = ok && path === "/tmp/video.mkv" }
    }
    function start() {
        startup.process.stdout.text = '{}'
        startup.timeout.triggered()
        startup.process.exited(0, 0)
        if (startupRuntime.ready || startup.error.indexOf("timed out") < 0) return "late startup result accepted"
        spectrumAdapter.active = true
        spectrumAdapter.active = false
        spectrumAdapter.stream.stdout.read("1;2;3")
        if (spectrumAdapter.samples.length !== 0) return "hidden spectrum accepted a late frame"
        spectrumAdapter.active = true
        if (spectrumAdapter.stream.running) return "spectrum restarted before previous exit"
        spectrumAdapter.stream.exited(0, 0)
        brightnessAdapter.active = true
        brightnessAdapter.readProcess.stdout.text = 'panel,backlight,40,40%,100'
        brightnessAdapter.readProcess.running = false; brightnessAdapter.readProcess.exited(0, 0)
        keyboardAdapter.active = true
        keyboardAdapter.readProcess.stdout.text = '{"keyboards":[{"main":true,"name":"kbd","active_keymap":"English"}]}'
        keyboardAdapter.readProcess.running = false; keyboardAdapter.readProcess.exited(0, 0)
        if (!keyboardAdapter.cycle("next")) return "keyboard cycle refused"
        keyboardAdapter.writeProcess.stdout.text = 'ok'
        keyboardAdapter.writeProcess.running = false; keyboardAdapter.writeProcess.exited(0, 0)
        if (!soundAdapter.play("switch")) return "sound request refused"
        soundAdapter.processObject.stdout.text = '{"played":true}'
        soundAdapter.processObject.running = false
        soundAdapter.processObject.exited(0, 0)
        notificationAdapter.serverObject.trackedNotifications = {values: [root.fakeNotification]}
        if (notificationAdapter.invokeById(root.fakeNotification, "open")) return "unadvertised action accepted"
        notificationAdapter.actionsVisible = true
        if (notificationAdapter.invokeById(root.fakeNotification, "unknown") || !notificationAdapter.invokeById(root.fakeNotification, "open")) return "action validation failed"
        if (!notificationAdapter.dismiss(root.fakeNotification) || notificationAdapter.dismiss({})) return "notification dismissal validation failed"
        if (root.actionCount !== 1 || root.dismissCount !== 1) return "notification action count wrong"
        notificationAdapter.queue = [{summary: "first"}, {summary: "second"}]
        notificationAdapter.drain()
        // Showing actions starts both probes by itself (Notifications.qml, the
        // actionsVisible handler). The harness used to set that flag and then
        // demand a probe first, which the adapter correctly refuses while one is
        // in flight -- so the assertion, not the adapter, was wrong. Finish the
        // probes the flag started, then assert a second request is accepted.
        notificationAdapter.historyWriter.running = false
        notificationAdapter.historyWriter.exited(0, 0)
        if (!notificationAdapter.ownerProbe.running || !notificationAdapter.historyReaderProcess.running)
            return "showing actions did not start the owner and history probes"
        notificationAdapter.ownerProbe.stdout.text = '{"available":true,"error":""}'
        notificationAdapter.ownerProbe.running = false; notificationAdapter.ownerProbe.exited(0, 0)
        notificationAdapter.historyReaderProcess.stdout.text = '{"schema_version":1,"items":[{"summary":"example"}]}'
        notificationAdapter.historyReaderProcess.running = false; notificationAdapter.historyReaderProcess.exited(0, 0)
        // A finished probe leaves the adapter free for the next request: the busy
        // flag is cleared by the exit handler, not by whoever asked.
        if (notificationAdapter.ownerBusy || notificationAdapter.historyBusy) return "probe stayed busy after exit"
        if (!notificationAdapter.refreshOwner()) return "second owner request refused"
        notificationAdapter.ownerProbe.stdout.text = '{"available":true,"error":""}'
        notificationAdapter.ownerProbe.running = false; notificationAdapter.ownerProbe.exited(0, 0)
        notificationAdapter.historyReaderProcess.stdout.text = '{"schema_version":1,"items":[{"summary":"example"}]}'
        notificationAdapter.historyReaderProcess.running = false; notificationAdapter.historyReaderProcess.exited(0, 0)
        if (!storeAdapter.request({action: "read"})) return "store request refused"
        storeAdapter.child.stdout.text = '{"items":[]}'
        storeAdapter.child.running = false; storeAdapter.child.exited(0, 0)
        if (!refreshingStore.request({action: "write"})) return "initial store request refused"
        refreshingStore.active = true
        if (!refreshingStore.refreshPending) return "refresh was not queued"
        refreshingStore.child.stdout.text = '{"items":[]}'
        refreshingStore.child.running = false; refreshingStore.child.exited(0, 0)
        inputAdapter.active = true
        inputAdapter.processObject.stdout.text = '{"pointers":["mouse-1"]}'
        inputAdapter.processObject.running = false; inputAdapter.processObject.exited(0, 0)
        nightAdapter.active = true
        nightAdapter.processObject.stdout.text = '{"enabled":true,"temperature":4200}'
        nightAdapter.processObject.running = false; nightAdapter.processObject.exited(0, 0)
        if (!screenshotAdapter.capture("screen")) return "capture request refused"
        screenshotAdapter.processObject.stdout.text = '{"path":"/tmp/capture.png"}'
        screenshotAdapter.processObject.running = false; screenshotAdapter.processObject.exited(0, 0)
        if (!recorderAdapter.start()) return "record request refused"
        recorderAdapter.processObject.stdout.read('{"status":"started"}')
        recorderAdapter.stop()
        recorderAdapter.processObject.stdout.read('{"status":"finished","path":"/tmp/video.mkv"}')
        recorderAdapter.processObject.running = false; recorderAdapter.processObject.exited(0, 0)
        return "ok"
    }
    function verify() {
        if (!spectrumAdapter.stream.running || spectrumAdapter.stoppingForInactivity) return "spectrum did not restart after visibility change"
        if (keyboardCompletions !== 1 || !keyboardSuccess || keyboardAdapter.layout !== "English") return "keyboard completion duplicated or lost"
        if (!brightnessAdapter.available || brightnessAdapter.percent !== 40) return "brightness exit ordering lost success"
        if (!brightnessAdapter.setPercent(50)) return "brightness write refused"
        brightnessAdapter.writeTimeout.triggered(); brightnessAdapter.writeProcess.exited(0, 0)
        if (brightnessAdapter.error.indexOf("timed out") < 0) return "brightness late completion accepted"
        brightnessAdapter.active = false
        if (completions !== 1 || !played || soundAdapter.busy) return "sound completion duplicated"
        if (notificationAdapter.queue.length !== 1 || notificationAdapter.queue[0].summary !== "second") return "notification queue lost an item"
        if (!notificationAdapter.available || notificationAdapter.history.length !== 1) return "notification probe result lost"
        if (!notificationAdapter.refreshOwner()) return "second owner request refused"
        notificationAdapter.ownerTimeout.triggered()
        notificationAdapter.ownerProbe.exited(0, 0)
        if (notificationAdapter.available || notificationAdapter.error.indexOf("timed out") < 0) return "late notification owner result accepted"
        if (!storeAdapter.available || storeAdapter.busy) return "store success lost"
        if (refreshingStore.refreshPending || !refreshingStore.busy || refreshingStore.pending.action !== "read") return "queued store refresh did not run"
        if (!inputAdapter.available || inputAdapter.pointers[0] !== "mouse-1") return "input success lost"
        if (!nightAdapter.available || nightAdapter.temperature !== 4200) return "night-light success lost"
        if (captureCount !== 1 || !captured) return "screenshot completion duplicated"
        if (recordingCount !== 1 || !recorded) return "recording completion duplicated"
        return "ok"
    }
}
