// Copyright (C) 2026 Safari — GPL-3.0-or-later
// Logical state requests; showing an actual window is not a verified IPC ack.
// UNTESTED-LIVE.
import QtQuick
import Quickshell.Io

QtObject {
    id: root
    property var registry: null
    property var host: null
    function status(name) {
        if (!registry || !Object.prototype.hasOwnProperty.call(registry.surfaces, name)) return "unknown"
        let surface = registry.surfaces[name]
        if (!surface.available) return "disabled"
        if (!surface.visible) return "closed"
        return host && host.loaded(name) ? "loaded" : "loading"
    }
    property var ipc: IpcHandler {
        target: "iarch.surface"
        function toggle(name: string): bool { return root.registry ? root.registry.change(name, "toggle") : false }
        function open(name: string): bool { return root.registry ? root.registry.change(name, "open") : false }
        function close(name: string): bool { return root.registry ? root.registry.change(name, "close") : false }
        function status(name: string): string { return root.status(name) }
        function lastError(): string { return root.registry ? root.registry.error : "Surface registry unavailable" }
        function mapped(name: string): bool { return root.host ? root.host.mapped(name) : false }
    }
}
