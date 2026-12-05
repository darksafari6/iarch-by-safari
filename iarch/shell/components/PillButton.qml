// Copyright (C) 2026 Safari — GPL-3.0-or-later
import QtQuick
import QtQuick.Controls
import "../runtime" as Runtime

Button {
    id: root
    opacity: enabled ? 1 : 0.55
    property bool roundShape: true
    implicitWidth: Math.max(96, label.implicitWidth + 32)
    implicitHeight: 40
    focusPolicy: Qt.StrongFocus
    Accessible.name: text
    contentItem: Text {
        id: label
        textFormat: Text.PlainText; text: root.text
        horizontalAlignment: Text.AlignHCenter
        verticalAlignment: Text.AlignVCenter
        color: root.enabled ? Runtime.Theme.text : Runtime.Theme.outline
        font.family: Runtime.Theme.fontUi
    }
    background: Rectangle {
        radius: root.roundShape ? height / 2 : Math.min(height / 2, Runtime.Theme.componentRadius("button"))
        color: root.down ? Runtime.Theme.outline : Runtime.Theme.surface
        border.width: root.activeFocus ? 2 : 1
        border.color: root.activeFocus || (root.enabled && root.hovered) ? Runtime.Theme.accent : Runtime.Theme.outline
    }
}
