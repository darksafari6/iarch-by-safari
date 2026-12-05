// Copyright (C) 2026 Safari — GPL-3.0-or-later
// Tests core bindings against synthetic Quickshell types; never starts a session.
import QtQuick
import "../../iarch/shell" as Shell

Item {
    id: root
    property var core: Shell.ShellCore { id: core; preview: true }
    function exercise(text) {
        if (!core.preview || core.notificationLoader.active || !core.surfaceHost.preview) return "preview isolation failed"
        let bundle = JSON.parse(text)
        for (let name of ["overview", "sidebar-right", "sidebar-left", "dock"]) bundle.surfaces[name].enabled = true
        if (!core.themeRuntime.acceptBundle(bundle, true)) return "reference bundle rejected"
        if (!core.surfaceHost.barLoader.activeAsync || !core.clock.active || !core.network.active) return "bar demand missing"
        if (core.stats.active || core.todo.active) return "hidden sidebar polling enabled"
        if (!core.surfaceRegistry.change("bar", "close")) return "close rejected"
        if (core.surfaceHost.barLoader.activeAsync || core.clock.active || core.network.active) return "bar demand not stopped"
        if (!core.surfaceRegistry.change("bar", "open")) return "reopen rejected"
        if (!core.surfaceHost.barLoader.activeAsync || !core.clock.active || !core.network.active) return "bar demand not restored"
        if (core.visualizer.active || core.brightness.active || core.bluetooth.active || core.compositor.active) return "hidden services active"
        if (!core.surfaceRegistry.change("dock", "open") || !core.visualizer.active || !core.media.active) return "dock services not started"
        if (!core.surfaceRegistry.change("sidebar-right", "open") || !core.brightness.active || !core.bluetooth.active || !core.audio.active || !core.keyboard.active || !core.nightLight.active) return "sidebar services not started"
        if (!core.surfaceRegistry.change("overview", "open") || !core.compositor.active) return "overview service not started"
        core.surfaceRegistry.change("dock", "close")
        if (core.visualizer.active || !core.media.active) return "dock demand not stopped or sidebar lost media"
        core.surfaceRegistry.change("sidebar-right", "close")
        core.surfaceRegistry.change("overview", "close")
        if (core.brightness.active || core.bluetooth.active || core.compositor.active || core.media.active || core.keyboard.active || core.nightLight.active) return "service demand not stopped"
        if (!core.surfaceRegistry.change("sidebar-left", "open") || !core.timer.active || !core.stopwatch.active || !core.todo.active) return "left sidebar services not started"
        core.surfaceRegistry.change("sidebar-left", "close")
        if (core.timer.active || core.stopwatch.active || core.todo.active || core.timer.ticker.running || core.stopwatch.ticker.running) return "left sidebar polling not stopped"
        return "ok"
    }
}
