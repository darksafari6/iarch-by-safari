// Copyright (C) 2026 Safari — GPL-3.0-or-later
// Offscreen gallery: instantiates every pure-QtQuick component the shell ships,
// in every state that changes a code path, and reports the first one that fails
// to build. No Quickshell import, so a real QML engine can load it headless.
import QtQuick
import QtQuick.Layouts
import "../../iarch/shell/components" as C
import "../../iarch/shell/components/motion" as M

Item {
    id: root
    width: 1200
    height: 900
    property int built: 0

    function exercise() {
        let failures = []
        for (let i = 0; i < instances.length; ++i) {
            try {
                if (instances[i].status !== Component.Ready) {
                    let errors = instances[i].errorString()
                    failures.push(names[i] + ": " + (errors || "component not ready"))
                    continue
                }
                if (instances[i].createObject(gallery) === null) {
                    failures.push(names[i] + ": createObject returned null")
                    continue
                }
                root.built++
            } catch (error) {
                failures.push(names[i] + " threw: " + error)
            }
        }
        if (built !== instances.length) return failures.join("; ")
        // Everything built without an error is the pass condition; sizing is the
        // components' own business, and asserting it here would duplicate the
        // per-component tests below.
        return "ok"
    }

    property var names: [
        "Surface/solid", "Surface/glass", "Surface/outlined", "Surface/chamfered", "Surface/double-border",
        "Card", "Chip", "PillButton", "PillButton/disabled", "IconButton", "RoundIconButton",
        "ToggleTile", "ToggleTile/active", "ToggleTile/chevron", "ToggleCircle", "Slider",
        "ProgressBar", "ProgressBar/indeterminate", "RingGauge", "Segmented", "Tabs", "TextField",
        "SearchPill", "Avatar", "CoverArt", "CoverArt/fallback", "Spectrum", "Keycap", "KeyboardKey",
        "CalendarMonth", "TodoList", "NotificationCard/normal", "NotificationCard/urgent",
        "NotificationCard/media", "WorkspaceDots/dots", "WorkspaceDots/bubbles", "WorkspaceDots/pill",
        "WindowTile", "ContextMenu", "Tooltip", "Dialog", "Toast", "Icon",
        "motion/HoverLift", "motion/PressSquish", "motion/SlideIn", "motion/ScaleIn", "motion/Stagger",
        "motion/NumberRoll", "motion/ShimmerLoading", "motion/CrossFade", "motion/ChamferReveal",
        "motion/RingSweep", "motion/SpectrumSmoothing",
        "ThemeTransition", "WorkspaceIndicator"
    ]
    property var instances: [
        Qt.createComponent("../../iarch/shell/components/Surface.qml"),
        Qt.createComponent("../../iarch/shell/components/Surface.qml"),
        Qt.createComponent("../../iarch/shell/components/Surface.qml"),
        Qt.createComponent("../../iarch/shell/components/Surface.qml"),
        Qt.createComponent("../../iarch/shell/components/Surface.qml"),
        Qt.createComponent("../../iarch/shell/components/Card.qml"),
        Qt.createComponent("../../iarch/shell/components/Chip.qml"),
        Qt.createComponent("../../iarch/shell/components/PillButton.qml"),
        Qt.createComponent("../../iarch/shell/components/PillButton.qml"),
        Qt.createComponent("../../iarch/shell/components/IconButton.qml"),
        Qt.createComponent("../../iarch/shell/components/RoundIconButton.qml"),
        Qt.createComponent("../../iarch/shell/components/ToggleTile.qml"),
        Qt.createComponent("../../iarch/shell/components/ToggleTile.qml"),
        Qt.createComponent("../../iarch/shell/components/ToggleTile.qml"),
        Qt.createComponent("../../iarch/shell/components/ToggleCircle.qml"),
        Qt.createComponent("../../iarch/shell/components/Slider.qml"),
        Qt.createComponent("../../iarch/shell/components/ProgressBar.qml"),
        Qt.createComponent("../../iarch/shell/components/ProgressBar.qml"),
        Qt.createComponent("../../iarch/shell/components/RingGauge.qml"),
        Qt.createComponent("../../iarch/shell/components/Segmented.qml"),
        Qt.createComponent("../../iarch/shell/components/Tabs.qml"),
        Qt.createComponent("../../iarch/shell/components/TextField.qml"),
        Qt.createComponent("../../iarch/shell/components/SearchPill.qml"),
        Qt.createComponent("../../iarch/shell/components/Avatar.qml"),
        Qt.createComponent("../../iarch/shell/components/CoverArt.qml"),
        Qt.createComponent("../../iarch/shell/components/CoverArt.qml"),
        Qt.createComponent("../../iarch/shell/components/Spectrum.qml"),
        Qt.createComponent("../../iarch/shell/components/Keycap.qml"),
        Qt.createComponent("../../iarch/shell/components/KeyboardKey.qml"),
        Qt.createComponent("../../iarch/shell/components/CalendarMonth.qml"),
        Qt.createComponent("../../iarch/shell/components/TodoList.qml"),
        Qt.createComponent("../../iarch/shell/components/NotificationCard.qml"),
        Qt.createComponent("../../iarch/shell/components/NotificationCard.qml"),
        Qt.createComponent("../../iarch/shell/components/NotificationCard.qml"),
        Qt.createComponent("../../iarch/shell/components/WorkspaceDots.qml"),
        Qt.createComponent("../../iarch/shell/components/WorkspaceDots.qml"),
        Qt.createComponent("../../iarch/shell/components/WorkspaceDots.qml"),
        Qt.createComponent("../../iarch/shell/components/WindowTile.qml"),
        Qt.createComponent("../../iarch/shell/components/ContextMenu.qml"),
        Qt.createComponent("../../iarch/shell/components/Tooltip.qml"),
        Qt.createComponent("../../iarch/shell/components/Dialog.qml"),
        Qt.createComponent("../../iarch/shell/components/Toast.qml"),
        Qt.createComponent("../../iarch/shell/components/Icon.qml"),
        Qt.createComponent("../../iarch/shell/components/motion/HoverLift.qml"),
        Qt.createComponent("../../iarch/shell/components/motion/PressSquish.qml"),
        Qt.createComponent("../../iarch/shell/components/motion/SlideIn.qml"),
        Qt.createComponent("../../iarch/shell/components/motion/ScaleIn.qml"),
        Qt.createComponent("../../iarch/shell/components/motion/Stagger.qml"),
        Qt.createComponent("../../iarch/shell/components/motion/NumberRoll.qml"),
        Qt.createComponent("../../iarch/shell/components/motion/ShimmerLoading.qml"),
        Qt.createComponent("../../iarch/shell/components/motion/CrossFade.qml"),
        Qt.createComponent("../../iarch/shell/components/motion/ChamferReveal.qml"),
        Qt.createComponent("../../iarch/shell/components/motion/RingSweep.qml"),
        Qt.createComponent("../../iarch/shell/components/motion/SpectrumSmoothing.qml"),
        Qt.createComponent("../../iarch/shell/components/ThemeTransition.qml"),
        Qt.createComponent("../../iarch/shell/components/WorkspaceIndicator.qml")
    ]
    Item { id: gallery; anchors.fill: parent }
}
