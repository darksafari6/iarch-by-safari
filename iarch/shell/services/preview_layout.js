// Copyright (C) 2026 Safari — GPL-3.0-or-later
// Enable the core's implemented preview panes without modifying the pack or
// exposing the unfinished keyboard. Runtime validation remains authoritative.
function withPreviewPanes(bundle) {
    if (!bundle || typeof bundle !== "object" || !bundle.surfaces || typeof bundle.surfaces !== "object") return bundle
    let copy = JSON.parse(JSON.stringify(bundle))
    let positions = {overview: "center", "sidebar-left": "left", "sidebar-right": "right", dock: "bottom"}
    for (let name of Object.keys(positions)) {
        if (copy.surfaces[name] && typeof copy.surfaces[name] === "object" && !Array.isArray(copy.surfaces[name])) {
            copy.surfaces[name].enabled = true
            copy.surfaces[name].position = positions[name]
        }
    }
    return copy
}
if (typeof module !== "undefined" && module.exports) module.exports = {withPreviewPanes: withPreviewPanes}
