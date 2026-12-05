// Copyright (C) 2026 Safari — GPL-3.0-or-later
// Shared session and isolated-preview shell core. UNTESTED-LIVE.
pragma ComponentBehavior: Bound
import QtQuick
import Quickshell
import "services" as Services
import "runtime" as Runtime
import "services/bar_layout.js" as BarLayout

ShellRoot {
    id: shell
    property string repository: String(Quickshell.env("IARCH_SHELL_ROOT") || "")
    property bool preview: false
    property var performance: Services.Performance { }
    property var surfaceRegistry: Runtime.SurfaceRegistry { id: registryObj }
    property var themeRuntime: Runtime.ThemeRuntime { id: runtimeObj; surfaceRegistry: registryObj }
    property var sounds: Services.Sounds { helper: shell.repository ? shell.repository + "/iarch/cli/shell_sound.py" : ""; themeId: runtimeObj.activeId }
    function shown(name) {
        let surface = registryObj.surfaces[name]
        return !!surface && surface.available && surface.visible
    }
    function barNeeds(block) {
        let bar = registryObj.surfaces.bar
        return shell.shown("bar") && BarLayout.blocks(bar.variant, bar.order).indexOf(block) >= 0
    }
    property var clock: Services.Clock { id: clock; active: shell.barNeeds("clock") || shell.shown("sidebar-left") }
    property var surfaceHost: Services.SurfaceHost {
        registry: registryObj
        preview: shell.preview
        services: ({clock: clock, battery: battery, network: network, audio: audio, media: media,
                    stats: stats, todo: todo, timer: timer, stopwatch: stopwatch, brightness: brightness, bluetooth: bluetooth,
                    compositor: compositor, visualizer: visualizer, keyboard: keyboard, nightLight: nightLight,
                    inputToggles: inputToggles, idle: idle,
                    screenshot: screenshot, recorder: recorder, launcher: launcher,
                    notifications: shell.notificationLoader.item})
        themeRuntime: runtimeObj
    }
    property var surfaceIpc: Services.SurfaceIpc { registry: registryObj; host: shell.surfaceHost }
    // Deliberately disabled unless explicitly opted in; shell switch remains guarded.
    property var notificationLoader: LazyLoader {
        active: !shell.preview && Quickshell.env("IARCH_ENABLE_NOTIFICATIONS") === "1"
        Services.Notifications {
            helper: shell.repository ? shell.repository + "/iarch/cli/shell_notifications.py" : ""
            actionsVisible: shell.shown("sidebar-right")
            imagesVisible: shell.shown("sidebar-right")
        }
    }
    property var stats: Services.Stats {
        id: stats
        helper: shell.repository ? shell.repository + "/iarch/cli/shell_stats.py" : ""
        active: shell.shown("sidebar-right") || shell.barNeeds("gauges")
    }
    property string configDirectory: String(Quickshell.env("IARCH_CONFIG_DIR") || ((Quickshell.env("HOME") || "") + "/.config/iarch"))
    property var gameMode: Services.GameMode { id: gameMode; path: shell.configDirectory.startsWith("/") ? shell.configDirectory + "/settings.json" : "" }
    property var gameQualityBinding: Binding { target: Runtime.Theme; property: "gameMode"; value: gameMode.active }
    property var reduceMotionBinding: Binding { target: Runtime.Theme; property: "systemReduceMotion"; value: gameMode.reduceMotion }
    property var battery: Services.Battery { id: battery }
    property var batteryQualityBinding: Binding {
        target: Runtime.Theme
        property: "lowBattery"
        value: battery.low
    }
    property var launcher: Services.LauncherService { id: launcher; helper: shell.repository ? shell.repository + "/iarch/cli/shell_launcher.py" : ""; active: shell.shown("overview") }
    property var todo: Services.Todo { id: todo; helper: shell.repository ? shell.repository + "/iarch/cli/shell_store_cli.py" : ""; active: shell.shown("sidebar-left") }
    property var timer: Services.TimerService { id: timer; helper: shell.repository ? shell.repository + "/iarch/cli/shell_store_cli.py" : ""; active: shell.shown("sidebar-left") }
    property var stopwatch: Services.Stopwatch { id: stopwatch; helper: shell.repository ? shell.repository + "/iarch/cli/shell_store_cli.py" : ""; active: shell.shown("sidebar-left") }
    property var compositor: Services.Compositor { id: compositor; active: shell.shown("overview") || shell.barNeeds("workspaces") || shell.barNeeds("window-title") }
    property var keyboard: Services.Keyboard { id: keyboard; active: shell.shown("sidebar-right") || shell.barNeeds("keyboard") }
    property var inputToggles: Services.InputToggles { id: inputToggles; helper: shell.repository ? shell.repository + "/iarch/cli/shell_input.py" : ""; active: shell.shown("sidebar-right") }
    property var idle: Services.Idle { id: idle; active: shell.shown("sidebar-right") }
    property var screenshot: Services.Screenshot { id: screenshot; helper: shell.repository ? shell.repository + "/iarch/cli/shell_screenshot.py" : "" }
    property var recorder: Services.Recorder { id: recorder; helper: shell.repository ? shell.repository + "/iarch/cli/shell_recorder.py" : "" }
    property var nightLight: Services.NightLight { id: nightLight; helper: shell.repository ? shell.repository + "/iarch/cli/shell_night_light.py" : ""; active: shell.shown("sidebar-right") }
    property var visualizer: Services.Visualizer { id: visualizer; configPath: shell.repository ? shell.repository + "/iarch/shell/services/cava.ini" : ""; active: shell.shown("dock") }
    property var audio: Services.Audio { id: audio; active: shell.shown("sidebar-right") }
    property var media: Services.Media { id: media; active: shell.shown("sidebar-right") || shell.shown("dock") || shell.barNeeds("media") }
    property var brightness: Services.Brightness { id: brightness; active: shell.shown("sidebar-right") }
    property var bluetooth: Services.Bluetooth { id: bluetooth; active: shell.shown("sidebar-right") || shell.barNeeds("bluetooth") }
    property var network: Services.Network {
        id: network
        helper: shell.repository ? shell.repository + "/iarch/cli/shell_network.py" : ""
        active: shell.barNeeds("wifi") || shell.shown("sidebar-right")
    }
    property var themeBridge: Services.ThemeBridge {
        id: bridgeObj
        helper: shell.repository ? shell.repository + "/iarch/cli/shell_projection.py" : ""
        runtime: runtimeObj
        startup: shell.startupTheme
        surfaceHost: shell.surfaceHost
    }
    property var startupTheme: Services.StartupTheme {
        helper: shell.repository ? shell.repository + "/iarch/cli/shell_projection.py" : ""
        referencePreview: shell.preview
        runtime: runtimeObj
        bridge: bridgeObj
    }
}
