// Copyright (C) 2026 Safari — GPL-3.0-or-later
// Small pure-QtQuick service controls for the isolated shell-core preview.
// Inputs: caller-supplied adapters. Outputs: explicit user requests only.
// UNTESTED-LIVE: requests are not confirmations of device state.
pragma ComponentBehavior: Bound
import QtQuick
import "../components" as C
import "../runtime" as Runtime

Column {
    id: root
    property string surfaceName: ""
    property var services: ({})
    readonly property var audio: services.audio || null
    readonly property var media: services.media || null
    readonly property var brightness: services.brightness || null
    readonly property var bluetooth: services.bluetooth || null
    readonly property var keyboard: services.keyboard || null
    readonly property var nightLight: services.nightLight || null
    readonly property var todo: services.todo || null
    readonly property var timer: services.timer || null
    readonly property var stopwatch: services.stopwatch || null
    property string submittedTask: ""
    spacing: Runtime.Theme.spacingSmall
    Connections {
        target: root.todo
        function onUpdated() {
            if (root.submittedTask && root.todo.pending.action === "add" && taskInput.text.trim() === root.submittedTask)
                taskInput.clear()
            root.submittedTask = ""
        }
    }

    Flow {
        width: root.width
        visible: root.surfaceName === "sidebar-right"
        height: visible ? implicitHeight : 0
        spacing: Runtime.Theme.spacingSmall
        C.PillButton {
            objectName: "muteButton"
            text: root.audio && root.audio.muted ? "Unmute" : "Mute"
            enabled: !!root.audio && root.audio.available
            onClicked: root.audio.setMuted(!root.audio.muted)
        }
        C.Slider {
            Accessible.name: "Output volume"
            enabled: !!root.audio && root.audio.available
            value: root.audio && root.audio.available ? root.audio.volume : 0
            onMoved: root.audio.setVolume(value)
        }
    }
    Flow {
        width: root.width
        visible: root.surfaceName === "sidebar-right"
        height: visible ? implicitHeight : 0
        spacing: Runtime.Theme.spacingSmall
        C.PillButton {
            text: root.bluetooth && root.bluetooth.powered ? "Bluetooth off" : "Bluetooth on"
            enabled: !!root.bluetooth && root.bluetooth.available
            onClicked: root.bluetooth.setPowered(!root.bluetooth.powered)
        }
        C.Slider {
            Accessible.name: "Screen brightness"
            from: 1; to: 100; stepSize: 1
            enabled: !!root.brightness && root.brightness.available && !root.brightness.writePending && !root.brightness.writeDraining
            value: root.brightness && root.brightness.available ? root.brightness.percent : 1
            onMoved: if (!pressed) root.brightness.setPercent(Math.round(value))
            onPressedChanged: if (!pressed && enabled) root.brightness.setPercent(Math.round(value))
        }
    }
    Flow {
        width: root.width
        visible: root.surfaceName === "sidebar-right"
        height: visible ? implicitHeight : 0
        spacing: Runtime.Theme.spacingSmall
        C.PillButton {
            text: root.keyboard && root.keyboard.available ? "Keyboard: " + root.keyboard.layout : "Keyboard unavailable"
            enabled: !!root.keyboard && root.keyboard.available && !root.keyboard.changing
            onClicked: root.keyboard.cycle("next")
        }
        C.PillButton {
            text: root.nightLight && root.nightLight.enabled ? "Night light off" : "Night light on"
            enabled: !!root.nightLight && root.nightLight.available && !root.nightLight.busy
            onClicked: root.nightLight.enabled ? root.nightLight.request("disable") : root.nightLight.request("set", 4500)
        }
    }
    Flow {
        width: root.width
        visible: root.surfaceName === "sidebar-right" || root.surfaceName === "dock"
        height: visible ? implicitHeight : 0
        spacing: Runtime.Theme.spacingSmall
        C.PillButton { text: "Previous"; enabled: !!root.media && root.media.canPrevious; onClicked: root.media.previous() }
        C.PillButton { text: root.media && root.media.playing ? "Pause" : "Play"; enabled: !!root.media && root.media.canToggle; onClicked: root.media.toggle() }
        C.PillButton { text: "Next"; enabled: !!root.media && root.media.canNext; onClicked: root.media.next() }
    }
    Flow {
        width: root.width
        visible: root.surfaceName === "sidebar-left"
        height: visible ? implicitHeight : 0
        spacing: Runtime.Theme.spacingSmall
        C.TextField {
            id: timerMinutes
            implicitWidth: 100
            placeholderText: "Minutes"
            Accessible.name: "Timer duration in minutes"
            inputMethodHints: Qt.ImhDigitsOnly
            validator: IntValidator { bottom: 1; top: 10080 }
            enabled: !!root.timer && root.timer.available && !root.timer.busy
        }
        C.PillButton {
            text: "Set timer"
            enabled: !!root.timer && root.timer.available && !root.timer.busy && timerMinutes.acceptableInput && timerMinutes.text.length > 0
            onClicked: root.timer.setSeconds(Number(timerMinutes.text) * 60)
        }
        C.PillButton { objectName: "timerStart"; text: "Start timer"; enabled: !!root.timer && root.timer.available && !root.timer.busy; onClicked: root.timer.start() }
        C.PillButton { text: "Pause timer"; enabled: !!root.timer && root.timer.available && !root.timer.busy; onClicked: root.timer.pause() }
        C.PillButton { text: "Reset timer"; enabled: !!root.timer && root.timer.available && !root.timer.busy; onClicked: root.timer.reset() }
    }
    Flow {
        width: root.width
        visible: root.surfaceName === "sidebar-left"
        height: visible ? implicitHeight : 0
        spacing: Runtime.Theme.spacingSmall
        C.PillButton { objectName: "watchStart"; text: "Start watch"; enabled: !!root.stopwatch && root.stopwatch.available && !root.stopwatch.busy; onClicked: root.stopwatch.start() }
        C.PillButton { text: "Pause watch"; enabled: !!root.stopwatch && root.stopwatch.available && !root.stopwatch.busy; onClicked: root.stopwatch.pause() }
        C.PillButton { text: "Reset watch"; enabled: !!root.stopwatch && root.stopwatch.available && !root.stopwatch.busy; onClicked: root.stopwatch.reset() }
    }
    Flow {
        width: root.width
        visible: root.surfaceName === "sidebar-left"
        height: visible ? implicitHeight : 0
        spacing: Runtime.Theme.spacingSmall
        C.TextField { id: taskInput; placeholderText: "New task"; Accessible.name: "New task"; maximumLength: 1000; enabled: !!root.todo && root.todo.available && !root.todo.busy }
        C.PillButton {
            text: "Add task"
            enabled: !!root.todo && root.todo.available && !root.todo.busy && taskInput.text.trim().length > 0
            onClicked: {
                let text = taskInput.text.trim()
                if (root.todo.add(text)) root.submittedTask = text
            }
        }
    }
    C.TodoList {
        width: root.width
        visible: root.surfaceName === "sidebar-left" && !!root.todo && root.todo.available
        height: visible ? implicitHeight : 0
        enabled: !!root.todo && !root.todo.busy
        items: root.todo && root.todo.available ? root.todo.items : []
        onToggled: function(itemId, done) { root.todo.toggle(itemId, done) }
        onRemoveRequested: function(itemId) { root.todo.remove(itemId) }
    }
    StoreRecovery { width: root.width; visible: root.surfaceName === "sidebar-left"; height: visible ? implicitHeight : 0; store: root.todo; label: "Tasks" }
    StoreRecovery { width: root.width; visible: root.surfaceName === "sidebar-left"; height: visible ? implicitHeight : 0; store: root.timer; label: "Timer" }
    StoreRecovery { width: root.width; visible: root.surfaceName === "sidebar-left"; height: visible ? implicitHeight : 0; store: root.stopwatch; label: "Stopwatch" }
}
