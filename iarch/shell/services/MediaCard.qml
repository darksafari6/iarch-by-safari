// Copyright (C) 2026 Safari — GPL-3.0-or-later
// Pure media view. Local artwork only; user actions are sent to the supplied
// media adapter. External player state is authoritative. UNTESTED-LIVE.
import QtQuick
import QtQuick.Layouts
import "../components" as C
import "../runtime" as Runtime

Column {
    id: root
    property var media: null
    spacing: Runtime.Theme.spacingSmall
    readonly property bool ready: !!media && media.available
    function formatTime(seconds) {
        if (typeof seconds !== "number" || !Number.isFinite(seconds) || seconds < 0) return "--:--"
        let n = Math.floor(seconds)
        let minutes = Math.floor(n / 60)
        let remainder = n % 60
        return minutes + ":" + (remainder < 10 ? "0" : "") + remainder
    }
    RowLayout {
        width: root.width
        C.CoverArt { Layout.preferredWidth: 72; Layout.preferredHeight: 72; localSource: root.ready ? root.media.artUrl : "" }
        ColumnLayout {
            Layout.fillWidth: true
            Text { Layout.fillWidth: true; text: root.ready ? String(root.media.title || "Untitled track") : "No media player"; textFormat: Text.PlainText; color: Runtime.Theme.text; font.family: Runtime.Theme.fontUi; font.bold: true; elide: Text.ElideRight }
            Text { Layout.fillWidth: true; text: root.ready ? String(root.media.artist || "") : ""; textFormat: Text.PlainText; color: Runtime.Theme.secondary; font.family: Runtime.Theme.fontUi; elide: Text.ElideRight }
            Text { Layout.fillWidth: true; text: root.ready ? String(root.media.album || "") : ""; textFormat: Text.PlainText; color: Runtime.Theme.secondary; font.family: Runtime.Theme.fontUi; elide: Text.ElideRight }
        }
    }
    RowLayout {
        width: root.width
        Text { text: root.formatTime(root.ready ? root.media.position : -1); color: Runtime.Theme.text; font.family: Runtime.Theme.fontMono }
        C.Slider {
            Layout.fillWidth: true
            Accessible.name: "Media position"
            from: 0
            to: root.ready && Number.isFinite(root.media.length) && root.media.length > 0 ? root.media.length : 1
            enabled: root.ready && root.media.canSeek && root.media.length > 0
            value: root.ready ? Math.max(0, Math.min(to, root.media.position)) : 0
            onMoved: if (!pressed && root.ready) root.media.seek(value)
            onPressedChanged: if (!pressed && enabled) root.media.seek(value)
        }
        Text { text: root.formatTime(root.ready ? root.media.length : -1); color: Runtime.Theme.text; font.family: Runtime.Theme.fontMono }
    }
}
