// Copyright (C) 2026 Safari — GPL-3.0-or-later
import QtQuick
import "../../runtime" as Runtime

QtObject {
    id: root
    property var samples: []
    property var smoothed: []
    property bool active: false
    property real factor: 0.35
    property bool settling: false
    function update() {
        let output = []
        let count = Math.min(128, samples.length)
        // A zero or invalid factor must not leave a permanent animation timer.
        let alpha = Runtime.Theme.animationsEnabled && Number.isFinite(factor) ? Math.max(0.01, Math.min(1, factor)) : 1
        let moving = false
        for (let i = 0; i < count; ++i) {
            let value = Math.max(0, Math.min(1, Number(samples[i]) || 0))
            let previous = Number(smoothed[i]) || 0
            let next = previous + alpha * (value - previous)
            if (Math.abs(value - next) < 0.001) next = value
            else moving = true
            output.push(next)
        }
        smoothed = output
        settling = moving
    }
    onSamplesChanged: {
        if (!active || !Runtime.Theme.animationsEnabled) update()
        else settling = true
    }
    onActiveChanged: if (active && Runtime.Theme.animationsEnabled) settling = true
    property Connections qualityChanges: Connections {
        target: Runtime.Theme
        function onAnimationsEnabledChanged() { if (!Runtime.Theme.animationsEnabled) root.update() }
    }
    property Timer timer: Timer {
        interval: Math.max(1, Math.round(1000 / Math.max(1, Runtime.Theme.spectrumFps)))
        repeat: true
        running: root.active && Runtime.Theme.animationsEnabled && root.settling
        onTriggered: root.update()
    }
}
