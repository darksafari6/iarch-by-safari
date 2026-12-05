// Copyright (C) 2026 Safari — GPL-3.0-or-later
// Synthetic test double for the keyboard-focus enum: values only, no compositor.
// The real type is a QML enum (WlrKeyboardFocus.OnDemand); a singleton cannot
// expose upper-case properties, so this double exposes the same three values as
// lower-case members and the harness asserts the numeric contract instead.
pragma Singleton
import QtQuick

QtObject {
    readonly property int none: 0
    readonly property int exclusive: 1
    readonly property int onDemand: 2
}
