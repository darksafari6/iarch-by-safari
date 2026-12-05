// Copyright (C) 2026 Safari — GPL-3.0-or-later
// Pure QML adapter doubles for explicit user request tests.
import QtQuick
import "../../iarch/shell/services" as Services

Item {
    id: root
    property int muteRequests: 0
    property int timerRequests: 0
    property int watchRequests: 0
    property var audio: QtObject {
        property bool available: true
        property bool muted: false
        property real volume: 0.5
        function setMuted(value) { root.muteRequests++; muted = value; return true }
        function setVolume(value) { return true }
    }
    property var timerAdapter: QtObject {
        property bool available: true
        property bool busy: false
        function start() { root.timerRequests++; return true }
        function pause() { return true }
        function setSeconds(value) { return true }
    }
    property var watchAdapter: QtObject {
        property bool available: true
        property bool busy: false
        function start() { root.watchRequests++; return true }
        function pause() { return true }
        function reset() { return true }
    }
    Services.ServiceControls {
        width: 360
        surfaceName: "sidebar-left"
        services: ({audio: root.audio, timer: root.timerAdapter, stopwatch: root.watchAdapter})
    }
}
