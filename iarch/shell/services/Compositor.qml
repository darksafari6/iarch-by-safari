// Copyright (C) 2026 Safari — GPL-3.0-or-later
// Event-driven Hyprland state via Quickshell. UNTESTED-LIVE.
import QtQuick
import Quickshell.Hyprland
import "compositor_request.js" as Requests

QtObject {
    id: root
    property bool active: false
    readonly property bool available: active && Hyprland.focusedMonitor !== null
    readonly property string error: active && !available ? "Compositor information unavailable" : ""
    readonly property var monitors: active ? Hyprland.monitors.values : []
    readonly property var workspaces: active ? Hyprland.workspaces.values : []
    readonly property var windows: active ? Hyprland.toplevels.values : []
    readonly property var focusedWorkspace: active ? Hyprland.focusedWorkspace : null
    readonly property var activeWindow: active ? Hyprland.activeToplevel : null
    // Never interpolate arbitrary text into a compositor command. Activation
    // is permitted only for a current, tracked workspace object.
    function activateWorkspace(id) {
        let workspace = Requests.workspaceToActivate(active, available, workspaces, id)
        if (!workspace) return false
        workspace.activate()
        return true
    }
    // Fixed dispatcher grammar; no user-supplied text is interpolated.
    // The return value means requested, not compositor-confirmed. UNTESTED-LIVE.
    function requestWorkspace(id) {
        if (!available || !Number.isInteger(id) || id < 1 || id > 10) return false
        Hyprland.dispatch("workspace " + String(id))
        return true
    }
    function toggleSpecialWorkspace() {
        if (!available) return false
        Hyprland.dispatch("togglespecialworkspace")
        return true
    }
    // A toplevel can vanish between drawing and activation. Only the current
    // tracked model is eligible, and activation goes through its native handle.
    function focusWindow(window) {
        if (!available || Array.from(windows).indexOf(window) < 0 || !window.wayland ||
                typeof window.wayland.activate !== "function") return false
        window.wayland.activate()
        return true
    }
    signal compositorEvent(var event)
    property Connections events: Connections {
        target: Hyprland
        enabled: root.active
        function onRawEvent(event) { root.compositorEvent(event) }
    }
}
