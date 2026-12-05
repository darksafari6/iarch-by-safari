// Copyright (C) 2026 Safari — GPL-3.0-or-later
// Synthetic test double for the layer-shell attached object. A pure-QML type
// cannot provide attached properties, so this double is a plain type whose
// properties the harness reads directly; the attached syntax in SurfaceWindow
// is checked by a text assertion and needs a live session (ENG-16).
import QtQuick

QtObject {
    property string namespace: ""
    property int keyboardFocus: 2
    property int layer: 0
    property int exclusiveZone: 0
    property bool exclusionMode: true
}
