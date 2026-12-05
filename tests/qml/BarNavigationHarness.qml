// Copyright (C) 2026 Safari — GPL-3.0-or-later
// Pure navigation harness with a synthetic surface registry.
import QtQuick
import "../../iarch/shell/services" as Services

Item {
    id: root
    property int requests: 0
    property string last: ""
    function exercise() {
        if (requests !== 0) return "request on creation"
        if (navigation.request("dock") || navigation.request("osk") || navigation.request("bogus")) return "invalid request accepted"
        if (requests !== 0 || !navigation.request("overview") || requests !== 1 || last !== "overview") return "valid request failed"
        navigation.surfaces = ({overview: {available: false, visible: false}})
        if (navigation.request("overview") || requests !== 1) return "disabled request accepted"
        return "ok"
    }
    Services.BarNavigation {
        id: navigation
        width: 300; height: 40
        surfaces: ({overview: {available: true, visible: false},
                    dock: {available: false, visible: false}})
        onToggleRequested: function(name) { root.requests++; root.last = name }
    }
}
