// Copyright (C) 2026 Safari — GPL-3.0-or-later
import QtQuick
import QtQuick.Effects
import "../runtime" as Runtime

Item {
    id: root
    // A closed name avoids interpreting user strings as filesystem paths or URLs.
    property string name: ""
    property string glyph: ""
    property color tint: Runtime.Theme.text
    readonly property var names: ["wifi", "battery", "bluetooth", "volume-2", "sun", "bell", "clock", "calendar", "search", "x", "settings"]
    readonly property bool known: names.indexOf(name) >= 0
    // A non-shader fallback keeps icons legible at reduced quality and when an
    // SVG cannot be loaded. Caller-provided glyphs take precedence.
    readonly property var fallbackGlyphs: ({wifi: "◉", battery: "▰", bluetooth: "ᛒ", "volume-2": "♪", sun: "☼", bell: "♢", clock: "◷", calendar: "▦", search: "⌕", x: "×", settings: "⚙"})
    implicitWidth: 24; implicitHeight: 24
    Accessible.name: name || glyph
    Image {
        id: iconImage
        anchors.fill: parent
        source: root.known && Runtime.Theme.shadersEnabled ? "../assets/icons/shell/" + root.name + ".svg" : ""
        sourceSize.width: Math.ceil(root.width)
        sourceSize.height: Math.ceil(root.height)
        fillMode: Image.PreserveAspectFit
        visible: false
    }
    Loader {
        id: tintLoader
        anchors.fill: parent
        active: root.known && iconImage.status === Image.Ready && Runtime.Theme.shadersEnabled
        sourceComponent: Component {
            MultiEffect { source: iconImage; colorization: 1; colorizationColor: root.tint }
        }
    }
    Text {
        anchors.fill: parent
        visible: !tintLoader.active
        textFormat: Text.PlainText; text: root.glyph || root.fallbackGlyphs[root.name] || "?"
        color: root.tint
        font.family: Runtime.Theme.fontUi
        horizontalAlignment: Text.AlignHCenter
        verticalAlignment: Text.AlignVCenter
    }
}
