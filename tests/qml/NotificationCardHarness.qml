// Copyright (C) 2026 Safari — GPL-3.0-or-later
// Pure-QML checks for notification action and image URL handling.
import QtQuick
import "../../iarch/shell/components" as C

Item {
    id: root
    width: 400; height: 300
    property string requested: ""
    C.CoverArt { id: art }
    C.NotificationCard {
        id: card
        title: "Example"; body: "Message"
        actions: [{identifier: "open", text: "Open"}]
        onActionRequested: function(identifier) { root.requested = identifier }
    }
    function exercise() {
        art.localSource = "https://example.invalid/image.png"
        if (art.safeSource !== "") return "remote image accepted"
        art.localSource = "image://qsimage/123"
        if (art.safeSource !== "") return "provider was not opt-in"
        art.allowNotificationProvider = true
        if (art.safeSource !== "image://qsimage/123") return "local provider rejected"
        art.localSource = "image://other/123"
        if (art.safeSource !== "") return "unknown provider accepted"
        card.actionRequested("open")
        return root.requested === "open" ? "ok" : "action signal lost"
    }
}
