// Copyright (C) 2026 Safari — GPL-3.0-or-later
pragma ComponentBehavior: Bound
import QtQuick
import "motion" as Motion
import "../runtime" as Runtime

Item {
    id: root
    property var samples: []
    property int barCount: Runtime.Theme.spectrumBars
    property int barSpacing: Runtime.Theme.spectrumSpacing
    readonly property int visibleBars: Math.max(0, Math.min(barCount, 128))
    readonly property real effectiveSpacing: visibleBars > 1 ? Math.max(0, Math.min(barSpacing, width / (visibleBars - 1))) : 0
    implicitWidth: 180
    implicitHeight: 50
    Accessible.name: "Audio spectrum"
    Motion.SpectrumSmoothing { id: smoothing; samples: root.samples; active: root.visible && root.samples.length > 0 }
    Item {
        anchors.fill: parent
        Repeater {
            model: root.visibleBars
            Rectangle {
                required property int index
                width: Math.max(0, (root.width - Math.max(0, root.visibleBars - 1) * root.effectiveSpacing) / Math.max(1, root.visibleBars))
                x: index * (width + root.effectiveSpacing)
                height: Math.max(2, root.height * Math.max(0, Math.min(1, Number(smoothing.smoothed[index] || 0))))
                y: root.height - height
                radius: width / 2
                color: Runtime.Theme.accent
            }
        }
    }
}
