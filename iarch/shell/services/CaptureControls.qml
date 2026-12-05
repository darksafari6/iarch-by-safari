// Copyright (C) 2026 Safari — GPL-3.0-or-later
// Explicit capture controls over caller-provided adapters. Nothing starts on
// creation; recording continues until explicitly stopped. UNTESTED-LIVE.
import QtQuick
import "../components" as C
import "../runtime" as Runtime

Column {
    id: root
    property var screenshot: null
    property var recorder: null
    spacing: Runtime.Theme.spacingSmall
    Text { text: "Capture"; color: Runtime.Theme.text; font.family: Runtime.Theme.fontUi; font.bold: true }
    Flow {
        width: root.width
        spacing: Runtime.Theme.spacingSmall
        C.PillButton {
            text: "Screenshot"
            enabled: !!root.screenshot && root.screenshot.available && !root.screenshot.busy
            onClicked: root.screenshot.capture("screen")
        }
        C.PillButton {
            text: "Capture region"
            enabled: !!root.screenshot && root.screenshot.available && !root.screenshot.busy
            onClicked: root.screenshot.capture("region")
        }
        C.PillButton {
            text: root.recorder && root.recorder.state !== "idle" ? "Stop recording" : "Record screen"
            enabled: !!root.recorder && root.recorder.available && root.recorder.state !== "stopping"
            onClicked: root.recorder.state === "idle" ? root.recorder.start() : root.recorder.stop()
        }
    }
    Text {
        width: root.width
        visible: !!root.recorder && root.recorder.state !== "idle"
        height: visible ? implicitHeight : 0
        text: root.recorder && root.recorder.state === "recording" ? "Recording screen without audio" : "Recorder " + (root.recorder ? root.recorder.state : "")
        textFormat: Text.PlainText; color: Runtime.Theme.secondary; font.family: Runtime.Theme.fontUi; wrapMode: Text.Wrap
    }
    Text {
        width: root.width
        visible: (!!root.screenshot && root.screenshot.error !== "") || (!!root.recorder && root.recorder.error !== "")
        height: visible ? implicitHeight : 0
        text: root.screenshot && root.screenshot.error ? root.screenshot.error : root.recorder ? root.recorder.error : ""
        textFormat: Text.PlainText; color: Runtime.Theme.error; font.family: Runtime.Theme.fontUi; wrapMode: Text.Wrap
    }
    Text {
        width: root.width
        visible: !root.recorder || root.recorder.state === "idle"
        height: visible ? implicitHeight : 0
        text: root.recorder && root.recorder.lastPath ? "Recording saved: " + root.recorder.lastPath : root.screenshot && root.screenshot.lastPath ? "Screenshot saved: " + root.screenshot.lastPath : ""
        textFormat: Text.PlainText; color: Runtime.Theme.secondary; font.family: Runtime.Theme.fontUi; wrapMode: Text.Wrap
    }
}
