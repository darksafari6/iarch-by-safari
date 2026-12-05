// Copyright (C) 2026 Safari — GPL-3.0-or-later
// Real-engine harness for the theme runtime: applies a projection from the CLI
// helper, then a deliberately broken one, and asserts the runtime keeps the last
// good theme instead of crashing. Runs under an actual QML engine, offscreen.
import QtQuick
import "../../iarch/shell/runtime" as Runtime

Item {
    id: root
    property var runtime: Runtime.ThemeRuntime { id: themeRuntime; surfaceRegistry: registry }
    property var registry: Runtime.SurfaceRegistry { id: surfaceRegistry }
    property int transitions: 0
    Connections {
        target: themeRuntime
        function onTransitionRequested(style, previousBackground) { root.transitions++ }
    }

    function exercise(bundleText) {
        let bundle = JSON.parse(bundleText)
        // 1. A valid bundle changes the live tokens, the id and the ready flag.
        if (!runtime.acceptBundle(bundle, true)) return "valid bundle rejected: " + runtime.error
        if (!runtime.ready || runtime.activeId !== bundle.theme.id) return "runtime not ready after apply"
        // colour properties render as #rrggbb strings; compare the rendered value.
        if (String(Runtime.Theme.accent) !== String(bundle.theme.palette.accent)) return "accent not applied: " + Runtime.Theme.accent + " != " + bundle.theme.palette.accent
        let accentAfterGood = Runtime.Theme.accent

        // 2. A bundle with an unknown key is refused, and the theme stays.
        let unknown = JSON.parse(bundleText)
        unknown.theme.unexpected = 1
        if (runtime.acceptBundle(unknown, true)) return "bundle with an unknown key accepted"
        if (Runtime.Theme.accent !== accentAfterGood) return "refused bundle changed the theme"
        if (runtime.activeId !== bundle.theme.id) return "refused bundle changed the id"

        // 3. A colour outside the palette grammar is refused.
        let badColour = JSON.parse(bundleText)
        badColour.theme.palette.accent = "red"
        if (runtime.acceptProjection(badColour.theme, true)) return "invented colour accepted"

        // 4. A surface with an unknown variant is refused as a whole bundle.
        // registry.js enforces the variant *grammar* (lower-case, bounded); which
        // variants a pack may name is pack validation's job in Python, so this
        // asserts the grammar refusal an offscreen engine can actually prove.
        let badSurface = JSON.parse(bundleText)
        badSurface.surfaces.bar.variant = "Invented Variant"
        if (runtime.acceptBundle(badSurface, true)) return "invented surface variant accepted"

        // 5. Shape and motion tokens reach the components' source of truth.
        if (!Runtime.Theme.tokens.shape || Runtime.Theme.radiusMedium !== bundle.theme.shape.radius.md)
            return "shape tokens not applied"
        // balanced quality applies a 0.75 animation scale, so compare the scaled value.
        if (Runtime.Theme.durationNormal !== Math.round(bundle.theme.motion.normal * 0.75)) return "motion tokens not applied"

        // 6. Reduce-motion is honoured even when the pack asks for animation.
        Runtime.Theme.systemReduceMotion = true
        if (Runtime.Theme.animationsEnabled) return "reduce-motion ignored"
        Runtime.Theme.systemReduceMotion = false

        // 7. A hard-swap of a second pack changes the token at once and asks for a
        //    transition. The rendered colour property animates toward the new
        //    token (Behavior on accent), so reading it synchronously would read a
        //    mid-animation value: the token is the source of truth here, and the
        //    signal is the proof the transition was requested.
        let second = JSON.parse(bundleText)
        second.theme.id = "second-pack"
        let swapped = second.theme.palette.accent
        second.theme.palette.accent = second.theme.palette.secondary
        second.theme.palette.secondary = swapped
        transitions = 0
        if (!runtime.acceptBundle(second, false)) return "second pack rejected: " + runtime.error
        if (String(Runtime.Theme.tokens.palette.accent) !== String(second.theme.palette.accent))
            return "hot swap did not change the token"
        if (runtime.activeId !== "second-pack") return "hot swap did not change the id"
        if (transitions !== 1) return "hot swap did not request exactly one transition"
        // 8. --no-transition suppresses it, and the token still changes.
        let third = JSON.parse(bundleText)
        third.theme.id = "third-pack"
        transitions = 0
        if (!runtime.acceptBundle(third, true)) return "third pack rejected"
        if (transitions !== 0) return "no-transition still asked for a transition"
        if (Runtime.Theme.tokens.id !== "third-pack") return "no-transition did not apply"
        return "ok"
    }
}
