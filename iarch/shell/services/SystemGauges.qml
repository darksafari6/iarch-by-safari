// Copyright (C) 2026 Safari — GPL-3.0-or-later
// Pure, bounded status gauges over supplied service samples. UNTESTED-LIVE.
pragma ComponentBehavior: Bound
import QtQuick
import "../components" as C
import "../runtime" as Runtime

Flow {
    id: root
    property var stats: null
    property var battery: null
    spacing: Runtime.Theme.spacingSmall
    readonly property var memory: stats && stats.available ? stats.sample.memory : null
    readonly property var disk: stats && stats.available ? stats.sample.disk : null
    function ratio(used, total) {
        return typeof used === "number" && typeof total === "number" && Number.isFinite(used) && Number.isFinite(total) && total > 0 ? Math.max(0, Math.min(1, used / total)) : 0
    }
    C.RingGauge {
        width: 72; height: 72
        value: root.stats && root.stats.available && root.stats.cpuPercent >= 0 ? root.stats.cpuPercent / 100 : 0
        label: root.stats && root.stats.available && root.stats.cpuPercent >= 0 ? "CPU\n" + Math.round(root.stats.cpuPercent) + "%" : "CPU\n–"
    }
    C.RingGauge {
        width: 72; height: 72
        value: root.memory ? root.ratio(root.memory.used, root.memory.total) : 0
        label: root.memory ? "RAM\n" + Math.round(value * 100) + "%" : "RAM\n–"
    }
    C.RingGauge {
        width: 72; height: 72
        value: root.disk ? root.ratio(root.disk.used, root.disk.total) : 0
        label: root.disk ? "Disk\n" + Math.round(value * 100) + "%" : "Disk\n–"
    }
    C.RingGauge {
        width: 72; height: 72
        value: root.battery && root.battery.available ? root.battery.percentage : 0
        label: root.battery && root.battery.available ? "Battery\n" + Math.round(value * 100) + "%" : "Battery\n–"
    }
}
