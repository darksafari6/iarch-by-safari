// Copyright (C) 2026 Safari — GPL-3.0-or-later
// Pure QtQuick transition policy checks; no compositor window is created.
import QtQuick
import "../../iarch/shell/runtime" as Runtime
import "../../iarch/shell/services" as Services

Item {
    id: root
    width: 300; height: 200
    Services.SurfaceEntrance { id: entrance; anchors.fill: parent; surfaceName: "bar"; edge: "top" }
    function exercise() {
        Runtime.Theme.systemReduceMotion = true
        entrance.reveal()
        if (entrance.progress !== 1) return "reduced motion did not finish immediately"
        let original = Runtime.Theme.tokens
        let copy = JSON.parse(JSON.stringify(original))
        copy.surfaceMotion.bar = {style: "none", duration: "slow"}
        Runtime.Theme.tokens = copy
        Runtime.Theme.systemReduceMotion = false
        entrance.reveal()
        if (entrance.progress !== 1) return "none transition animated"
        if (entrance.durationMs !== Runtime.Theme.durationSlow) return "slow duration not projected"
        Runtime.Theme.tokens = original
        return "ok"
    }
}
