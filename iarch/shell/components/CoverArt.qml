// Copyright (C) 2026 Safari — GPL-3.0-or-later
import QtQuick
import "../runtime" as Runtime

Rectangle {
    id: root
    // Only a local file may be passed. Never fetch remote album art implicitly.
    property url localSource: ""
    // Notification image providers are local toolkit providers, not network URLs.
    // Other uses remain restricted to file URLs by default.
    property bool allowNotificationProvider: false
    readonly property string safeSource: {
        let url = String(localSource)
        return url.startsWith("file://") || (allowNotificationProvider && /^image:\/\/(qsimage|qspixmap|icon)\//.test(url)) ? url : ""
    }
    implicitWidth: 120
    implicitHeight: 120
    radius: Runtime.Theme.radiusMedium
    color: Runtime.Theme.surface
    border.color: Runtime.Theme.outline
    clip: true
    gradient: Gradient {
        GradientStop { position: 0; color: Runtime.Theme.surface }
        GradientStop { position: 1; color: Runtime.Theme.outline }
    }
    Image {
        anchors.fill: parent
        source: root.safeSource
        fillMode: Image.PreserveAspectCrop
        asynchronous: true
        visible: status === Image.Ready
    }
}
