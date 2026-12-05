// Copyright (C) 2026 Safari — GPL-3.0-or-later
// Interactive component state matrix for the isolated gallery.
// Inputs: user-selected enabled/checked state. Outputs: local preview only.
pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls as Controls
import "components" as C
import "runtime" as Runtime

Column {
    id: root
    property bool controlsEnabled: true
    property bool checkedState: false
    property int selectedIndex: 0
    spacing: Runtime.Theme.spacingMedium
    Text {
        width: root.width
        text: "Interactive state matrix: toggle availability and selection, then use Tab, Space and the pointer to inspect focus, hover and press."
        color: Runtime.Theme.secondary; font.family: Runtime.Theme.fontUi; wrapMode: Text.Wrap
    }
    Flow {
        width: root.width
        spacing: Runtime.Theme.spacingMedium
        Controls.CheckBox { text: "Enable examples"; checked: root.controlsEnabled; onToggled: root.controlsEnabled = checked }
        Controls.CheckBox { text: "Checked examples"; checked: root.checkedState; onToggled: root.checkedState = checked }
    }
    Flow {
        width: root.width
        spacing: Runtime.Theme.spacingLarge
        C.PillButton { text: "Action"; enabled: root.controlsEnabled }
        C.IconButton { iconText: "+"; Accessible.name: "Add example"; enabled: root.controlsEnabled }
        C.RoundIconButton { iconText: "×"; Accessible.name: "Close example"; enabled: root.controlsEnabled }
        C.WindowTile { text: "Window"; iconText: "□"; enabled: root.controlsEnabled }
        C.ToggleTile { label: "Tile"; checked: root.checkedState; enabled: root.controlsEnabled; onClicked: root.checkedState = checked }
        C.ToggleCircle { label: "Circle"; checked: root.checkedState; enabled: root.controlsEnabled; onClicked: root.checkedState = checked }
        C.Slider { Accessible.name: "Example slider"; value: 0.5; enabled: root.controlsEnabled }
        C.Segmented { options: ["One", "Two"]; selectedIndex: root.selectedIndex; enabled: root.controlsEnabled; onSelected: function(index) { root.selectedIndex = index } }
        C.Tabs { options: ["One", "Two"]; selectedIndex: root.selectedIndex; enabled: root.controlsEnabled; onSelected: function(index) { root.selectedIndex = index } }
        C.TextField { placeholderText: "Example field"; Accessible.name: "Example text field"; enabled: root.controlsEnabled }
        C.SearchPill { enabled: root.controlsEnabled }
        C.KeyboardKey { text: "A"; enabled: root.controlsEnabled }
        C.WorkspaceDots { count: 4; current: root.selectedIndex; enabled: root.controlsEnabled; onSelected: function(index) { root.selectedIndex = index % 2 } }
    }
}
