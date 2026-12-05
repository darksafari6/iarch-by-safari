// Copyright (C) 2026 Safari — GPL-3.0-or-later
// Theme-ordered, pure QtQuick bar. Actions are forwarded to caller adapters;
// compositor state and layer-shell positioning remain UNTESTED-LIVE.
pragma ComponentBehavior: Bound
import QtQuick
import "../components" as C
import "../runtime" as Runtime
import "bar_layout.js" as Layout

Item {
    id: root
    property string variant: "wide-bell"
    property var order: []
    property var services: ({})
    property var surfaces: ({})
    property bool vertical: false
    signal toggleRequested(string name)
    readonly property var compositor: services.compositor || null
    readonly property var clock: services.clock || null
    readonly property var battery: services.battery || null
    readonly property var network: services.network || null
    readonly property var bluetooth: services.bluetooth || null
    readonly property var keyboard: services.keyboard || null
    readonly property var media: services.media || null
    readonly property var notifications: services.notifications || null
    readonly property var stats: services.stats || null
    readonly property var entries: Layout.blocks(variant, order)
    readonly property bool floating: variant === "pills" || variant === "center"
    readonly property int currentWorkspace: compositor && compositor.focusedWorkspace && compositor.focusedWorkspace.id >= 1 && compositor.focusedWorkspace.id <= 10 ? compositor.focusedWorkspace.id : 1
    function toggle(name) {
        if (surfaces && surfaces[name] && surfaces[name].available === true) toggleRequested(name)
    }
    Flickable {
        anchors.fill: parent
        clip: true
        contentWidth: root.vertical ? width : blocks.implicitWidth
        contentHeight: root.vertical ? blocks.implicitHeight : height
        flickableDirection: root.vertical ? Flickable.VerticalFlick : Flickable.HorizontalFlick
        boundsBehavior: Flickable.StopAtBounds
        Flow {
            id: blocks
            flow: root.vertical ? Flow.TopToBottom : Flow.LeftToRight
            spacing: root.floating ? Runtime.Theme.spacingMedium : Runtime.Theme.spacingSmall
            width: root.vertical ? parent.width : implicitWidth
            height: root.vertical ? implicitHeight : parent.height
            Repeater {
                model: root.entries
                Rectangle {
                    id: block
                    required property string modelData
                    width: Math.max(0, loader.implicitWidth + (root.floating ? 12 : 0))
                    height: Math.max(40, loader.implicitHeight)
                    radius: root.floating ? height / 2 : Runtime.Theme.radiusSmall
                    color: root.floating ? Runtime.Theme.surface : "transparent"
                    border.width: root.floating ? Runtime.Theme.borderWidth : 0
                    border.color: Runtime.Theme.outline
                    Loader {
                        id: loader
                        anchors.centerIn: parent
                        sourceComponent: block.modelData === "workspaces" ? workspaceBlock :
                                         block.modelData === "media" ? mediaBlock :
                                         block.modelData === "clock" ? clockBlock :
                                         block.modelData === "gauges" ? gaugeBlock :
                                         block.modelData === "window-title" ? titleBlock :
                                         block.modelData === "settings" ? settingsBlock :
                                         block.modelData === "search" ? searchBlock :
                                         block.modelData === "notifications" ? notificationsBlock :
                                         block.modelData === "capture" ? captureBlock : statusBlock
                    }
                    Component {
                        id: workspaceBlock
                        C.WorkspaceIndicator {
                            current: root.currentWorkspace
                            occupied: root.compositor && root.compositor.available ? Array.from(root.compositor.workspaces).map(function(w) { return w.id }).filter(function(id) { return id >= 1 && id <= 10 }) : []
                            style: root.variant === "pills" ? "pill-group" : root.variant === "center" ? "bubbles" : "dots"
                            enabled: !!root.compositor && root.compositor.available
                            onWorkspaceRequested: function(id) { root.compositor.requestWorkspace(id) }
                            onSpecialRequested: root.compositor.toggleSpecialWorkspace()
                        }
                    }
                    Component {
                        id: mediaBlock
                        C.PillButton {
                            text: root.media && root.media.available ? String(root.media.title || "Media").slice(0, 30) + (root.media.playing ? "  ❚❚" : "  ▶") : "Media"
                            enabled: !!root.media && root.media.canToggle
                            onClicked: root.media.toggle()
                        }
                    }
                    Component {
                        id: clockBlock
                        Column {
                            spacing: 0
                            Text { anchors.horizontalCenter: parent.horizontalCenter; text: root.clock && root.clock.available ? root.clock.timeText : "--:--"; color: Runtime.Theme.text; font.family: Runtime.Theme.fontUi; font.bold: true }
                            Text { anchors.horizontalCenter: parent.horizontalCenter; text: root.clock && root.clock.available ? Qt.formatDate(root.clock.now, "d MMM") : ""; color: Runtime.Theme.secondary; font.family: Runtime.Theme.fontUi; font.pixelSize: 10 }
                        }
                    }
                    Component {
                        id: gaugeBlock
                        Row {
                            spacing: Runtime.Theme.spacingSmall
                            C.RingGauge { width: 40; height: 40; value: root.stats && root.stats.available && root.stats.cpuPercent >= 0 ? root.stats.cpuPercent / 100 : 0; label: root.stats && root.stats.cpuPercent >= 0 ? Math.round(root.stats.cpuPercent) + "%" : "–" }
                            C.RingGauge { width: 40; height: 40; value: root.battery && root.battery.available ? root.battery.percentage : 0; label: root.battery && root.battery.available ? Math.round(root.battery.percentage * 100) + "%" : "–" }
                        }
                    }
                    Component {
                        id: titleBlock
                        Text { width: 140; text: root.compositor && root.compositor.activeWindow ? String(root.compositor.activeWindow.title || "").slice(0, 200) : "Desktop"; textFormat: Text.PlainText; color: Runtime.Theme.text; font.family: Runtime.Theme.fontUi; elide: Text.ElideRight; verticalAlignment: Text.AlignVCenter }
                    }
                    Component { id: settingsBlock; C.IconButton { iconText: "⚙"; Accessible.name: "System status"; onClicked: root.toggle("sidebar-right") } }
                    Component { id: searchBlock; C.IconButton { iconText: "⌕"; Accessible.name: "Search and overview"; onClicked: root.toggle("overview") } }
                    Component { id: notificationsBlock; C.PillButton { text: "Notifications " + (root.notifications && root.notifications.available ? root.notifications.count : "–"); onClicked: root.toggle("sidebar-right") } }
                    Component { id: captureBlock; C.IconButton { iconText: "▣"; Accessible.name: "Screenshot controls"; onClicked: root.toggle("sidebar-right") } }
                    Component {
                        id: statusBlock
                        Text {
                            textFormat: Text.PlainText
                            text: block.modelData === "wifi" ? (root.network && root.network.available ? "Wi-Fi " + (root.network.ssid || "off") : "Wi-Fi –") :
                                  block.modelData === "bluetooth" ? (root.bluetooth && root.bluetooth.available && root.bluetooth.powered ? "Bluetooth on" : "Bluetooth –") :
                                  block.modelData === "keyboard" ? (root.keyboard && root.keyboard.available ? root.keyboard.layout : "Keyboard –") :
                                  root.battery && root.battery.available ? "Battery " + Math.round(root.battery.percentage * 100) + "%" : "Battery –"
                            color: Runtime.Theme.text; font.family: Runtime.Theme.fontUi; verticalAlignment: Text.AlignVCenter
                        }
                    }
                }
            }
        }
    }
}
