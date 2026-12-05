// Copyright (C) 2026 Safari — GPL-3.0-or-later
// Resolve a bounded bar block order from a theme variant. Unknown block names
// are ignored; user-supplied order never becomes a component path or command.
var known = ["window-title", "settings", "media", "search", "workspaces", "clock", "gauges", "keyboard", "wifi", "bluetooth", "battery", "notifications", "capture"]
var defaults = {
    hex: ["settings", "search", "workspaces", "clock", "gauges", "notifications"],
    pills: ["media", "workspaces", "clock", "wifi", "battery"],
    center: ["media", "workspaces", "clock", "battery", "wifi", "bluetooth"],
    "wide-stats": ["window-title", "media", "workspaces", "clock", "gauges", "capture", "keyboard", "wifi", "bluetooth"],
    "wide-bell": ["window-title", "media", "workspaces", "clock", "gauges", "capture", "keyboard", "wifi", "bluetooth", "notifications"]
}
function blocks(variant, order) {
    let fallback = defaults[variant] || defaults["wide-bell"]
    if (!Array.isArray(order) || order.length === 0) return fallback.slice()
    let result = []
    for (let value of order.slice(0, 32))
        if (known.indexOf(value) >= 0 && result.indexOf(value) < 0) result.push(value)
    return result
}
if (typeof module !== "undefined" && module.exports) module.exports = {blocks: blocks}
