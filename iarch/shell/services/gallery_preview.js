// Copyright (C) 2026 Safari — GPL-3.0-or-later
// Derive an isolated gallery sample from an already validated reference bundle.
// The sample is never persisted, catalogued, or used by the session engine.
function alternate(bundle, roundedFamily, monoFamily) {
    if (!bundle || !bundle.theme || !bundle.theme.palette || !bundle.theme.shape) return null
    let result = JSON.parse(JSON.stringify(bundle))
    let theme = result.theme
    theme.id = "dynamic-reference-alternate"
    let accent = theme.palette.accent
    theme.palette.accent = theme.palette.secondary
    theme.palette.secondary = accent
    theme.radius.small = 2
    theme.radius.medium = 4
    theme.radius.large = 8
    theme.shape.radius.sm = 2
    theme.shape.radius.md = 4
    theme.shape.radius.lg = 8
    theme.shape.chamfer = 12
    theme.shape.border_style = "double"
    theme.surfaceStyle = "outlined"
    theme.transition = "wipe"
    if (typeof roundedFamily === "string" && roundedFamily.length > 0 && roundedFamily.length <= 120)
        theme.fonts.ui = roundedFamily
    if (typeof monoFamily === "string" && monoFamily.length > 0 && monoFamily.length <= 120)
        theme.fonts.display = monoFamily
    return result
}
if (typeof module !== "undefined" && module.exports) module.exports = {alternate: alternate}
