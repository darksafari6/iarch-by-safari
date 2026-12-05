// Copyright (C) 2026 Safari — GPL-3.0-or-later
// Resolve a bounded workspace request only against the current tracked model.
function workspaceToActivate(active, available, workspaces, id) {
    if (!active || !available || !Number.isInteger(id) || id < 1 || id > 10 || !workspaces) return null
    let workspace = Array.from(workspaces).find(function(item) { return item && item.id === id })
    return workspace && typeof workspace.activate === "function" ? workspace : null
}
if (typeof module !== "undefined" && module.exports) module.exports = {workspaceToActivate: workspaceToActivate}
