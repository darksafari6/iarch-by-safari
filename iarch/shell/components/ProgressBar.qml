// Copyright (C) 2026 Safari — GPL-3.0-or-later
// Themed determinate and indeterminate progress with a reduced-motion fallback.
import QtQuick
import QtQuick.Controls as Controls
import "../runtime" as Runtime

Controls.ProgressBar {
    id: root
    implicitWidth: 180
    implicitHeight: 8
    // Driven by the animation below; read by the bar's `x`. Declared explicitly
    // so the value the shell reads is a property of this component rather than an
    // implementation detail of the animation that writes it.
    property real phase: 0
    background: Rectangle { radius: height / 2; color: Runtime.Theme.surface; border.color: Runtime.Theme.outline }
    contentItem: Item {
        Rectangle {
            width: root.indeterminate ? parent.width * 0.3 : parent.width * root.visualPosition
            height: parent.height
            x: root.indeterminate ? (parent.width - width) * (Runtime.Theme.animationsEnabled ? root.phase : 0.5) : 0
            radius: height / 2
            color: Runtime.Theme.accent
        }
    }
    SequentialAnimation {
        running: root.indeterminate && root.visible && Runtime.Theme.animationsEnabled
        loops: Animation.Infinite
        NumberAnimation {
            target: root; property: "phase"; from: 0; to: 1
            duration: Math.max(1, Runtime.Theme.durationSlow * 3); easing.type: Runtime.Theme.easing
        }
        NumberAnimation {
            target: root; property: "phase"; from: 1; to: 0
            duration: Math.max(1, Runtime.Theme.durationSlow * 3); easing.type: Runtime.Theme.easing
        }
    }
}
