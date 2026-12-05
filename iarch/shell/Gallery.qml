// Copyright (C) 2026 Safari — GPL-3.0-or-later
// Standalone QtQuick gallery; the host supplies validated theme choices.
pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls
import "components" as C
import "components/motion" as Motion
import "runtime" as Runtime

Window {
    id: root
    title: "iArch by Safari — Component Gallery"
    width: 1000; height: 760
    minimumWidth: 600; minimumHeight: 400
    color: Runtime.Theme.background
    property var transitionRuntime: null
    property var themes: []
    property string error: ""
    property bool showMotionSamples: true
    property string lastExampleAction: ""
    property var exampleTasks: [{id: "one", text: "Example task", done: false}, {id: "two", text: "Completed task", done: true}]
    signal themeRequested(string themeId)
    function updateTask(itemId, done) {
        exampleTasks = exampleTasks.map(function(item) { return item.id === itemId ? {id: item.id, text: item.text, done: done} : item })
    }
    function removeTask(itemId) { exampleTasks = exampleTasks.filter(function(item) { return item.id !== itemId }) }

    ScrollView {
        anchors.fill: parent
        contentWidth: availableWidth
        Column {
            width: parent.width
            padding: 20
            spacing: Runtime.Theme.spacingLarge
            Text { text: "Component Gallery"; color: Runtime.Theme.text; font.pixelSize: 26; font.family: Runtime.Theme.fontUi }
            Row {
                spacing: Runtime.Theme.spacingMedium
                Text { text: "Theme"; color: Runtime.Theme.text; anchors.verticalCenter: parent.verticalCenter }
                ComboBox {
                    id: themePicker
                    model: root.themes
                    enabled: count > 0
                    onActivated: root.themeRequested(String(currentText))
                }
                Text { text: "Current: " + Runtime.Theme.tokens.id; color: Runtime.Theme.text; anchors.verticalCenter: parent.verticalCenter }
            }
            Row {
                spacing: Runtime.Theme.spacingMedium
                Text { text: "Preview quality"; color: Runtime.Theme.text; anchors.verticalCenter: parent.verticalCenter }
                ComboBox {
                    model: ["ultra", "high", "balanced", "low"]
                    currentIndex: model.indexOf(Runtime.Theme.tokens.quality)
                    Accessible.name: "Preview quality"
                    onActivated: {
                        let copy = JSON.parse(JSON.stringify(Runtime.Theme.tokens))
                        copy.quality = String(currentText)
                        Runtime.Theme.tokens = copy
                    }
                }
                CheckBox {
                    text: "Reduce motion"
                    checked: Runtime.Theme.systemReduceMotion
                    onToggled: Runtime.Theme.systemReduceMotion = checked
                }
            }
            Text { text: root.error; color: Runtime.Theme.error; visible: root.error.length > 0; wrapMode: Text.Wrap; width: parent.width - 40; textFormat: Text.PlainText }
            Text {
                width: parent.width - 40
                text: "Use Tab and Shift+Tab to inspect focus, Space to activate controls, and the pointer to inspect hover. Open the menu and dialog to inspect their states."
                color: Runtime.Theme.secondary; font.family: Runtime.Theme.fontUi; wrapMode: Text.Wrap
            }
            Text { text: "Components and variants"; color: Runtime.Theme.text; font.family: Runtime.Theme.fontDisplay; font.pixelSize: 20 }
            Flow {
                width: parent.width - 40
                spacing: Runtime.Theme.spacingLarge
                C.Surface { implicitWidth: 210; implicitHeight: 90; surfaceStyle: "solid"; Text { anchors.centerIn: parent; text: "Solid"; color: Runtime.Theme.text } }
                C.Surface { implicitWidth: 210; implicitHeight: 90; surfaceStyle: "glass"; Text { anchors.centerIn: parent; text: "Glass"; color: Runtime.Theme.text } }
                C.Surface { implicitWidth: 210; implicitHeight: 90; surfaceStyle: "outlined"; highlighted: true; Text { anchors.centerIn: parent; text: "Outlined"; color: Runtime.Theme.text } }
                C.Card { implicitWidth: 210; implicitHeight: 90; Text { anchors.centerIn: parent; text: "Card"; color: Runtime.Theme.text } }
                C.Chip { text: "Chip" }
                C.Chip { text: "Active"; active: true }
                C.PillButton { text: "Button" }
                C.PillButton { text: "Disabled"; enabled: false }
                C.IconButton { iconText: "+"; Accessible.name: "Add" }
                C.RoundIconButton { iconText: "×"; Accessible.name: "Close" }
                C.ToggleTile { label: "Inactive"; iconText: "○"; showChevron: true }
                C.ToggleTile { label: "Active"; iconText: "●"; checked: true }
                C.ToggleCircle { label: "Off" }
                C.ToggleCircle { label: "On"; checked: true }
                C.Slider { value: 0.6 }
                C.ProgressBar { value: 0.65 }
                C.RingGauge { value: 0.72; label: "72%" }
                C.Segmented { options: ["One", "Two", "Three"]; selectedIndex: 1 }
                C.Tabs { options: ["Overview", "Details"] }
                C.TextField { placeholderText: "Text field" }
                C.SearchPill { }
                C.Avatar { initials: "IS" }
                C.CoverArt { }
                C.Spectrum { samples: [0.1, 0.25, 0.5, 0.8, 0.4, 0.2, 0.3]; barCount: 7 }
                C.Keycap { label: "Ctrl" }
                C.KeyboardKey { text: "A" }
                C.CalendarMonth { }
                C.TodoList {
                    items: root.exampleTasks
                    onToggled: function(itemId, done) { root.updateTask(itemId, done) }
                    onRemoveRequested: function(itemId) { root.removeTask(itemId) }
                }
                C.NotificationCard {
                    title: "Notification"; body: "A regular notification"
                    actions: [{identifier: "open", text: "Open"}, {identifier: "reply", text: "Reply"}]
                    onActionRequested: function(identifier) { root.lastExampleAction = "Notification action: " + identifier }
                    onDismissed: root.lastExampleAction = "Notification dismissal requested"
                }
                C.NotificationCard { title: "Urgent"; body: "An urgent notification"; variant: "urgent" }
                C.NotificationCard {
                    title: "Track title"; body: "Artist"; variant: "media"
                    onPreviousRequested: root.lastExampleAction = "Previous track requested"
                    onToggleRequested: root.lastExampleAction = "Play or pause requested"
                    onNextRequested: root.lastExampleAction = "Next track requested"
                }
                C.WorkspaceDots { count: 5; current: 1; shape: "dots"; onSelected: function(index) { current = index } }
                C.WorkspaceDots { count: 5; current: 2; shape: "bubbles"; onSelected: function(index) { current = index } }
                C.WorkspaceDots { count: 5; current: 3; shape: "pill"; onSelected: function(index) { current = index } }
                C.WorkspaceIndicator { current: 2; occupied: [1, 2, 4]; style: "pill-group" }
                C.WindowTile { text: "Window"; iconText: "□" }
                C.Toast { message: "Saved successfully" }
                C.Icon { name: "wifi"; glyph: "★" }
                C.PillButton { text: "Menu"; onClicked: menu.open() }
                C.PillButton { text: "Dialog"; onClicked: dialog.open() }
                C.PillButton { id: tooltipButton; text: "Tooltip"; onHoveredChanged: tip.visible = hovered || activeFocus; onActiveFocusChanged: tip.visible = hovered || activeFocus }
            }
            Text { text: root.lastExampleAction; visible: text !== ""; color: Runtime.Theme.secondary; font.family: Runtime.Theme.fontUi; textFormat: Text.PlainText }
            C.PillButton { text: "Reset example tasks"; onClicked: root.exampleTasks = [{id: "one", text: "Example task", done: false}, {id: "two", text: "Completed task", done: true}] }
            Text { text: "Control states and boundaries"; color: Runtime.Theme.text; font.family: Runtime.Theme.fontDisplay; font.pixelSize: 20 }
            Flow {
                width: parent.width - 40
                spacing: Runtime.Theme.spacingLarge
                C.PillButton { text: "Disabled button"; enabled: false }
                C.PillButton { text: "Pressed button"; down: true }
                C.IconButton { iconText: "+"; Accessible.name: "Disabled add"; enabled: false }
                C.RoundIconButton { iconText: "×"; Accessible.name: "Disabled close"; enabled: false }
                C.WindowTile { text: "Disabled window"; iconText: "□"; enabled: false }
                C.ToggleTile { label: "Disabled off"; enabled: false }
                C.ToggleTile { label: "Disabled on"; checked: true; enabled: false }
                C.ToggleCircle { label: "Off"; enabled: false }
                C.ToggleCircle { label: "On"; checked: true; enabled: false }
                C.Slider { value: 0; Accessible.name: "Minimum slider" }
                C.Slider { value: 1; Accessible.name: "Maximum slider" }
                C.Slider { value: 0.5; enabled: false; Accessible.name: "Disabled slider" }
                C.ProgressBar { value: 0; Accessible.name: "Empty progress" }
                C.ProgressBar { value: 1; Accessible.name: "Complete progress" }
                C.ProgressBar { indeterminate: true; Accessible.name: "Indeterminate progress" }
                C.ProgressBar { value: 0.5; enabled: false; Accessible.name: "Disabled progress" }
                C.RingGauge { value: 0; label: "Empty" }
                C.RingGauge { value: 1; label: "Full" }
                C.Segmented { options: ["First", "Second"]; selectedIndex: 0 }
                C.Segmented { options: ["Disabled", "Selection"]; selectedIndex: 1; enabled: false }
                C.TextField { text: "Filled text"; Accessible.name: "Filled text field" }
                C.TextField { placeholderText: "Disabled field"; enabled: false; Accessible.name: "Disabled text field" }
                C.TextField { text: "Read-only text"; readOnly: true; Accessible.name: "Read-only text field" }
                C.SearchPill { enabled: false; Accessible.name: "Disabled search" }
                C.Tabs { options: ["Overview", "Details"]; selectedIndex: 1; enabled: false }
                C.Chip { text: "Disabled chip"; enabled: false }
                C.KeyboardKey { text: "A"; enabled: false }
                C.CalendarMonth { selectedDay: 15 }
                C.TodoList { items: [] }
                C.Icon { name: "missing"; glyph: "?" }
                C.CoverArt { localSource: "https://example.invalid/blocked.png"; Accessible.name: "Remote image blocked, fallback cover" }
                C.Spectrum { samples: []; barCount: 7 }
            }
            Text { text: "Interactive controls"; color: Runtime.Theme.text; font.family: Runtime.Theme.fontDisplay; font.pixelSize: 20 }
            GalleryStates { width: parent.width - 40 }
            Text { text: "Motion examples"; color: Runtime.Theme.text; font.family: Runtime.Theme.fontDisplay; font.pixelSize: 20 }
            C.PillButton { text: root.showMotionSamples ? "Hide examples" : "Show examples"; onClicked: root.showMotionSamples = !root.showMotionSamples }
            Flow {
                width: parent.width - 40
                spacing: Runtime.Theme.spacingLarge
                Motion.SlideIn {
                    width: 140; height: 56; shown: root.showMotionSamples; edge: "left"
                    C.Chip { anchors.centerIn: parent; text: "Slide" }
                }
                Motion.ScaleIn {
                    width: 140; height: 56; shown: root.showMotionSamples
                    C.Chip { anchors.centerIn: parent; text: "Scale" }
                }
                Motion.CrossFade {
                    width: 140; height: 56; shown: root.showMotionSamples
                    C.Chip { anchors.centerIn: parent; text: "Cross-fade" }
                }
                Motion.ChamferReveal {
                    width: 140; height: 56; shown: root.showMotionSamples; chamfer: Math.max(8, Runtime.Theme.chamfer)
                    C.Chip { anchors.centerIn: parent; text: "Reveal" }
                }
                Motion.Stagger {
                    width: 140; height: 56; shown: root.showMotionSamples; index: 2
                    C.Chip { anchors.centerIn: parent; text: "Stagger" }
                }
                Motion.HoverLift {
                    width: 140; height: 56; hovered: hoverArea.containsMouse
                    C.Chip { anchors.centerIn: parent; text: "Hover me" }
                    MouseArea { id: hoverArea; anchors.fill: parent; hoverEnabled: true }
                }
                Motion.PressSquish {
                    width: 140; height: 56; pressed: pressArea.pressed
                    C.Chip { anchors.centerIn: parent; text: "Press me" }
                    MouseArea { id: pressArea; anchors.fill: parent }
                }
                Motion.ShimmerLoading { active: root.showMotionSamples }
                Motion.NumberRoll { value: root.showMotionSamples ? 100 : 0; decimals: 0 }
            }
        }
    }
    C.ThemeTransition { id: transition; anchors.fill: parent; z: 100 }
    Connections { target: root.transitionRuntime; function onTransitionRequested(style, previousBackground) { transition.play(style, previousBackground) } }
    C.ContextMenu { id: menu; MenuItem { text: "Example" } }
    C.Dialog { id: dialog; title: "Example dialog"; standardButtons: Dialog.Ok | Dialog.Cancel }
    C.Tooltip { id: tip; parent: tooltipButton; text: "Example tooltip"; x: 0; y: -implicitHeight }
}
