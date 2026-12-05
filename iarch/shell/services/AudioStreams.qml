// Copyright (C) 2026 Safari — GPL-3.0-or-later
// Pure audio device and stream controls. Adapter validates tracked objects;
// actions represent requests and do not claim PipeWire acknowledgement.
// UNTESTED-LIVE.
pragma ComponentBehavior: Bound
import QtQuick
import "../components" as C
import "../runtime" as Runtime

Column {
    id: root
    property var audio: null
    spacing: Runtime.Theme.spacingSmall
    readonly property bool microphoneReady: !!audio && audio.microphoneAvailable
    readonly property var streamItems: audio && audio.available && audio.streams ? Array.from(audio.streams).slice(0, 64) : []
    Text { text: "Microphone"; color: Runtime.Theme.text; font.family: Runtime.Theme.fontUi }
    Flow {
        width: root.width
        spacing: Runtime.Theme.spacingSmall
        C.PillButton {
            text: root.microphoneReady && root.audio.microphoneMuted ? "Unmute microphone" : "Mute microphone"
            enabled: root.microphoneReady
            onClicked: root.audio.setMicrophoneMuted(!root.audio.microphoneMuted)
        }
        C.Slider {
            Accessible.name: "Microphone volume"
            enabled: root.microphoneReady
            value: root.microphoneReady ? root.audio.microphoneVolume : 0
            onMoved: root.audio.setMicrophoneVolume(value)
        }
    }
    Text { text: "Application audio"; color: Runtime.Theme.text; font.family: Runtime.Theme.fontUi }
    Text {
        visible: root.streamItems.length === 0
        height: visible ? implicitHeight : 0
        text: "No audio streams available"
        textFormat: Text.PlainText; color: Runtime.Theme.secondary; font.family: Runtime.Theme.fontUi
    }
    Repeater {
        model: root.streamItems
        Column {
            id: streamRow
            required property var modelData
            width: root.width
            spacing: Runtime.Theme.spacingSmall
            Text {
                width: parent.width
                text: String(streamRow.modelData.description || streamRow.modelData.nickname || streamRow.modelData.name || "Audio stream").slice(0, 200)
                textFormat: Text.PlainText; color: Runtime.Theme.text; font.family: Runtime.Theme.fontUi; elide: Text.ElideRight
            }
            Flow {
                width: parent.width
                spacing: Runtime.Theme.spacingSmall
                C.PillButton {
                    text: streamRow.modelData.audio && streamRow.modelData.audio.muted ? "Unmute" : "Mute"
                    enabled: !!root.audio && root.audio.streamReady(streamRow.modelData)
                    onClicked: root.audio.setStreamMuted(streamRow.modelData, !streamRow.modelData.audio.muted)
                }
                C.Slider {
                    Accessible.name: "Application volume"
                    enabled: !!root.audio && root.audio.streamReady(streamRow.modelData)
                    value: enabled ? Math.max(0, Math.min(1, streamRow.modelData.audio.volume)) : 0
                    onMoved: root.audio.setStreamVolume(streamRow.modelData, value)
                }
            }
        }
    }
}
