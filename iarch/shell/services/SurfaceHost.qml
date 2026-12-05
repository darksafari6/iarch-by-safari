// Copyright (C) 2026 Safari — GPL-3.0-or-later
// Each enabled visible surface owns its loader; hidden windows are destroyed.
// Placeholder windows do not constitute finished themed surfaces. UNTESTED-LIVE.
pragma ComponentBehavior: Bound
import QtQuick
import Quickshell

QtObject {
    id: root
    property var registry: null
    property var themeRuntime: null
    property bool preview: false
    property var services: ({})
    function shown(name) {
        return registry && registry.surfaces[name] && registry.surfaces[name].available && registry.surfaces[name].visible
    }
    function configuration(name) { return registry && registry.surfaces[name] ? registry.surfaces[name] : ({position: "center", variant: "default"}) }
    // LazyLoader.active becomes true after its asynchronous item is created.
    // Do not read item here: upstream forces completion while it is loading.
    // This is object readiness, not evidence of compositor presentation.
    function loaded(name) {
        let loaders = {bar: root.barLoader, overview: root.overviewLoader,
                       "sidebar-right": root.sidebar_rightLoader, "sidebar-left": root.sidebar_leftLoader,
                       dock: root.dockLoader, osk: root.oskLoader}
        return !!(Object.prototype.hasOwnProperty.call(loaders, name) && shown(name) && loaders[name].active)
    }
    function mapped(name) {
        if (!loaded(name)) return false
        let loaders = {bar: root.barLoader, overview: root.overviewLoader,
                       "sidebar-right": root.sidebar_rightLoader, "sidebar-left": root.sidebar_leftLoader,
                       dock: root.dockLoader, osk: root.oskLoader}
        if (!loaders[name]) return false
        let window = loaders[name].item
        // Backing-window visibility is stronger than a logical loader state,
        // but is not proof of a rendered frame or compositor presentation.
        return !!window && window.backingWindowVisible === true
    }
    function anyMapped() {
        return ["bar", "overview", "sidebar-right", "sidebar-left", "dock", "osk"].some(function(name) { return root.mapped(name) })
    }
    property var barLoader: LazyLoader {
        activeAsync: !!root.shown("bar")
        SurfaceWindow { surfaceName: "bar"; configuration: root.configuration("bar"); registry: root.registry; services: root.services; preview: root.preview; themeRuntime: root.themeRuntime }
    }
    property var overviewLoader: LazyLoader {
        activeAsync: !!root.shown("overview")
        SurfaceWindow { surfaceName: "overview"; configuration: root.configuration("overview"); registry: root.registry; services: root.services; preview: root.preview; themeRuntime: root.themeRuntime }
    }
    property var sidebar_rightLoader: LazyLoader {
        activeAsync: !!root.shown("sidebar-right")
        SurfaceWindow { surfaceName: "sidebar-right"; configuration: root.configuration("sidebar-right"); registry: root.registry; services: root.services; preview: root.preview; themeRuntime: root.themeRuntime }
    }
    property var sidebar_leftLoader: LazyLoader {
        activeAsync: !!root.shown("sidebar-left")
        SurfaceWindow { surfaceName: "sidebar-left"; configuration: root.configuration("sidebar-left"); registry: root.registry; services: root.services; preview: root.preview; themeRuntime: root.themeRuntime }
    }
    property var dockLoader: LazyLoader {
        activeAsync: !!root.shown("dock")
        SurfaceWindow { surfaceName: "dock"; configuration: root.configuration("dock"); registry: root.registry; services: root.services; preview: root.preview; themeRuntime: root.themeRuntime }
    }
    property var oskLoader: LazyLoader {
        activeAsync: !!root.shown("osk")
        SurfaceWindow { surfaceName: "osk"; configuration: root.configuration("osk"); registry: root.registry; services: root.services; preview: root.preview; themeRuntime: root.themeRuntime }
    }
}
