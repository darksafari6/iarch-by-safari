// Copyright (C) 2026 Safari — GPL-3.0-or-later
// Pure QtQuick entrance animation for a lazily loaded shell surface.
// Inputs: surface name and edge. Outputs: caller content; no shell APIs.
// UNTESTED-LIVE: compositor window creation and rendered transitions.
import QtQuick
import "../runtime" as Runtime

Item {
    id: root
    property string surfaceName: "bar"
    property string edge: "top"
    property real progress: 1
    readonly property var motion: Runtime.Theme.surfaceMotion[surfaceName] || ({style: "none", duration: "normal"})
    readonly property string style: motion.style
    readonly property int durationMs: motion.duration === "fast" ? Runtime.Theme.durationFast :
                                      motion.duration === "slow" ? Runtime.Theme.durationSlow : Runtime.Theme.durationNormal
    default property alias content: contentItem.data
    function reveal() {
        animation.stop()
        if (!Runtime.Theme.animationsEnabled || style === "none" || durationMs <= 0) { progress = 1; return }
        progress = 0
        animation.start()
    }
    Component.onCompleted: reveal()
    Connections {
        target: Runtime.Theme
        function onAnimationsEnabledChanged() {
            if (!Runtime.Theme.animationsEnabled) { animation.stop(); root.progress = 1 }
        }
    }
    NumberAnimation { id: animation; target: root; property: "progress"; from: 0; to: 1; duration: root.durationMs; easing.type: Runtime.Theme.easing }
    Item {
        id: contentItem
        anchors.fill: parent
        opacity: root.style === "fade" || root.style === "scale" ? root.progress : 1
        scale: root.style === "scale" ? 0.94 + root.progress * 0.06 : 1
        transform: Translate {
            x: root.style !== "slide" ? 0 : root.edge === "left" ? -root.width * (1 - root.progress) : root.edge === "right" ? root.width * (1 - root.progress) : 0
            y: root.style !== "slide" ? 0 : root.edge === "top" ? -root.height * (1 - root.progress) : root.edge === "bottom" ? root.height * (1 - root.progress) : 0
        }
    }
}
