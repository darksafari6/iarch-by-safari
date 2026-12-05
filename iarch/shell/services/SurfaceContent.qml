// Copyright (C) 2026 Safari — GPL-3.0-or-later
// Minimal, read-only shell-core status view. Full surface designs belong to
// subsequent milestones. Pure QtQuick so it can be loaded without Quickshell.
// UNTESTED-LIVE: compositor geometry and real service bindings.
pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls
import "../runtime" as Runtime
import "../components" as Components

Item {
    id: root
    property string surfaceName: ""
    property var services: ({})
    property var surfaces: ({})
    property bool vertical: false
    signal toggleRequested(string name)
    readonly property var clock: services.clock || null
    readonly property var battery: services.battery || null
    readonly property var network: services.network || null
    readonly property var audio: services.audio || null
    readonly property var media: services.media || null
    readonly property var stats: services.stats || null
    readonly property var todo: services.todo || null
    readonly property var timer: services.timer || null
    readonly property var stopwatch: services.stopwatch || null
    readonly property var brightness: services.brightness || null
    readonly property var bluetooth: services.bluetooth || null
    readonly property var visualizer: services.visualizer || null
    readonly property var compositor: services.compositor || null
    readonly property string clockLabel: clock && clock.available ? clock.timeText : "Clock unavailable"
    readonly property string batteryLabel: battery && battery.available ? "Battery " + Math.round(battery.percentage * 100) + "%" : "Battery unavailable"
    readonly property string networkLabel: network && network.available ? (network.ssid || "No Wi-Fi connection") : "Network unavailable"
    readonly property string audioLabel: audio && audio.available ? (audio.muted ? "Audio muted" : "Volume " + Math.round(audio.volume * 100) + "%") : "Audio unavailable"
    readonly property string mediaLabel: media && media.available ? (media.title || "Untitled track") : "No media player"
    readonly property string cpuLabel: stats && stats.available && stats.cpuPercent >= 0 ? "CPU " + Math.round(stats.cpuPercent) + "%" : "CPU unavailable"
    readonly property string todoLabel: todo && todo.available ? "Tasks " + todo.items.length : "Tasks unavailable"
    readonly property string timerLabel: timer && timer.available ? "Timer " + Math.ceil(timer.remaining) + " s" : "Timer unavailable"
    readonly property string stopwatchLabel: stopwatch && stopwatch.available ? "Stopwatch " + Math.floor(stopwatch.elapsed) + " s" : "Stopwatch unavailable"
    readonly property string brightnessLabel: brightness && brightness.available ? "Brightness " + brightness.percent + "%" : "Brightness unavailable"
    readonly property string bluetoothLabel: bluetooth && bluetooth.available ? (bluetooth.powered ? "Bluetooth on" : "Bluetooth off") : "Bluetooth unavailable"
    readonly property string workspaceLabel: compositor && compositor.available ? "Workspaces " + compositor.workspaces.length : "Compositor unavailable"

    BarNavigation {
        id: navigation
        visible: root.surfaceName === "bar"
        anchors.left: parent.left
        anchors.top: parent.top
        anchors.margins: Runtime.Theme.spacingSmall
        width: root.vertical ? 40 : 4 * (40 + Runtime.Theme.spacingSmall)
        height: root.vertical ? 4 * (40 + Runtime.Theme.spacingSmall) : 40
        vertical: root.vertical
        surfaces: root.surfaces
        onToggleRequested: function(name) { root.toggleRequested(name) }
    }
    Text {
        visible: root.surfaceName === "bar" && !root.vertical
        anchors.left: navigation.right
        anchors.right: parent.right
        anchors.verticalCenter: parent.verticalCenter
        anchors.margins: Runtime.Theme.spacingMedium
        textFormat: Text.PlainText
        text: root.clockLabel + "   " + root.batteryLabel + "   " + root.networkLabel
        horizontalAlignment: Text.AlignRight
        verticalAlignment: Text.AlignVCenter
        elide: Text.ElideRight
        color: Runtime.Theme.text
        font.family: Runtime.Theme.fontUi
    }
    Text {
        visible: root.surfaceName === "bar" && root.vertical
        anchors.top: navigation.bottom
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.margins: Runtime.Theme.spacingSmall
        textFormat: Text.PlainText
        text: root.clock && root.clock.available ? root.clock.timeText.replace(":", "\n") : "–"
        horizontalAlignment: Text.AlignHCenter
        color: Runtime.Theme.text
        font.family: Runtime.Theme.fontUi
    }
    ScrollView {
        anchors.fill: parent
        anchors.margins: Runtime.Theme.spacingLarge
        visible: root.surfaceName !== "bar"
        contentWidth: availableWidth
        Column {
        width: parent.width
        spacing: Runtime.Theme.spacingMedium
        Text {
            width: parent.width
            text: root.surfaceName === "sidebar-right" ? "System status" :
                  root.surfaceName === "sidebar-left" ? "Today" : root.surfaceName
            color: Runtime.Theme.text
            font.family: Runtime.Theme.fontDisplay
            font.pixelSize: 20
            elide: Text.ElideRight
        }
        Components.Spectrum {
            width: parent.width
            visible: root.surfaceName === "dock"
            height: visible ? implicitHeight : 0
            samples: root.visualizer ? root.visualizer.samples : []
        }
        Repeater {
            model: root.surfaceName === "sidebar-right" ?
                   [root.batteryLabel, root.networkLabel, root.audioLabel, root.mediaLabel, root.cpuLabel, root.brightnessLabel, root.bluetoothLabel] :
                   root.surfaceName === "sidebar-left" ?
                   [root.clock && root.clock.available ? root.clock.dateText : "Date unavailable", root.todoLabel, root.timerLabel, root.stopwatchLabel] :
                   root.surfaceName === "overview" ? [root.workspaceLabel] :
                   root.surfaceName === "dock" ? [root.mediaLabel] : []
            Text {
                required property string modelData
                width: parent.width
                textFormat: Text.PlainText
                text: modelData
                color: Runtime.Theme.text
                font.family: Runtime.Theme.fontUi
                elide: Text.ElideRight
            }
        }
        SystemGauges {
            width: parent.width
            visible: root.surfaceName === "sidebar-right"
            height: visible ? implicitHeight : 0
            stats: root.stats
            battery: root.battery
        }
        MediaCard {
            width: parent.width
            visible: root.surfaceName === "sidebar-right" || root.surfaceName === "dock"
            height: visible ? implicitHeight : 0
            media: root.media
        }
        OverviewContent {
            width: parent.width
            visible: root.surfaceName === "overview"
            height: visible ? implicitHeight : 0
            compositor: root.compositor
        }
        Components.CalendarMonth {
            visible: root.surfaceName === "sidebar-left" && !!root.clock && root.clock.available
            height: visible ? implicitHeight : 0
            year: root.clock && root.clock.available ? root.clock.now.getFullYear() : new Date().getFullYear()
            month: root.clock && root.clock.available ? root.clock.now.getMonth() : new Date().getMonth()
        }
        ServiceControls { width: parent.width; surfaceName: root.surfaceName; services: root.services }
        AudioStreams {
            width: parent.width
            visible: root.surfaceName === "sidebar-right"
            height: visible ? implicitHeight : 0
            audio: root.audio
        }
        CaptureControls {
            width: parent.width
            visible: root.surfaceName === "sidebar-right"
            height: visible ? implicitHeight : 0
            screenshot: root.services.screenshot || null
            recorder: root.services.recorder || null
        }
        NotificationList {
            width: parent.width
            visible: root.surfaceName === "sidebar-right" && !!root.services.notifications
            height: visible ? implicitHeight : 0
            service: root.services.notifications || null
        }
        }
    }
}
