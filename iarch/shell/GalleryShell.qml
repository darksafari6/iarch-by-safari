// Copyright (C) 2026 Safari — GPL-3.0-or-later
// Isolated preview; it never starts a notification server or session surfaces.
// UNTESTED-LIVE: Process and Window lifecycle require a real Quickshell session.
import QtQuick
import Quickshell
import Quickshell.Io
import "runtime" as Runtime
import "services/gallery_preview.js" as GalleryPreview

ShellRoot {
    id: root
    property string repository: String(Quickshell.env("IARCH_SHELL_ROOT") || "")
    property string helper: repository + "/iarch/cli/shell_projection.py"
    property bool listing: repository !== ""
    property bool loading: repository !== ""
    property int loadSequence: 0
    property bool alternateReference: false
    property var registry: Runtime.SurfaceRegistry { id: registry }
    property var runtime: Runtime.ThemeRuntime { id: themeRuntime; surfaceRegistry: registry }
    property var gallery: Gallery {
        id: gallery
        transitionRuntime: themeRuntime
        themes: ["dynamic-reference"]
        Component.onCompleted: themes = ["dynamic-reference", "dynamic-reference-alternate"]
        error: root.repository === "" ? "Shell repository path is unavailable." : ""
        visible: true
        onClosing: Qt.quit()
        onThemeRequested: function(themeId) {
            if (!/^[a-z][a-z0-9]*(-[a-z0-9]+)*$/.test(themeId) || root.loading || projection.running) {
                error = "Theme request is invalid or another request is running."
                return
            }
            error = ""
            root.alternateReference = themeId === "dynamic-reference-alternate"
            projection.command = ["python3", root.helper, themeId === "dynamic-reference" || root.alternateReference ? "--reference-preview" : themeId]
            root.loadSequence += 1
            root.loading = true
            projection.running = true
        }
    }
    property Timer listTimeout: Timer {
        interval: 10000
        running: root.listing
        onTriggered: {
            if (!root.listing) return
            root.listing = false; gallery.error = "Theme catalogue helper timed out."
            listProcess.running = false
        }
    }
    property Timer projectionTimeout: Timer {
        interval: 10000
        running: root.loading
        onTriggered: {
            if (!root.loading) return
            root.loading = false; gallery.error = "Theme projection helper timed out."
            projection.running = false
        }
    }
    property var listProcess: Process {
        id: listProcess
        command: ["python3", root.helper, "--list"]
        running: root.repository !== ""
        stdout: StdioCollector { id: listOutput }
        stderr: StdioCollector { id: listError }
        onRunningChanged: if (!running && root.listing) Qt.callLater(function() {
            if (!listProcess.running && root.listing) {
                root.listing = false; gallery.error = "Unable to start theme catalogue helper."
            }
        })
        onExited: function(exitCode, exitStatus) {
            if (!root.listing) return
            root.listing = false
            if (exitCode !== 0 || exitStatus !== 0) {
                gallery.error = "Unable to list installed themes: " + listError.text.slice(0, 500)
                return
            }
            try {
                if (listOutput.text.length > 65536) throw new Error("catalogue too large")
                let names = JSON.parse(listOutput.text)
                if (!Array.isArray(names) || names.length > 256 || !names.every(function(x) { return typeof x === "string" && /^[a-z][a-z0-9]*(-[a-z0-9]+)*$/.test(x) })) throw new Error("invalid catalogue")
                // The alternate is a gallery-only derived sample, never an
                // installed or applicable pack. Do not shadow it with a name
                // from the user catalogue.
                gallery.themes = ["dynamic-reference", "dynamic-reference-alternate"].concat(names.filter(function(name) { return name !== "dynamic-reference-alternate" }))
            } catch (e) { gallery.error = "Unable to parse theme catalogue." }
        }
    }
    property var projectionProcess: Process {
        id: projection
        // Load the bundled reference only in this isolated gallery; it is not
        // selectable by the session theme apply command.
        command: ["python3", root.helper, "--reference-preview"]
        running: root.repository !== ""
        stdout: StdioCollector { id: projectionOutput }
        stderr: StdioCollector { id: projectionError }
        onRunningChanged: if (!running && root.loading) {
            let sequence = root.loadSequence
            Qt.callLater(function() {
                if (!projection.running && root.loading && root.loadSequence === sequence) {
                    root.loading = false; gallery.error = "Unable to start theme projection helper."
                }
            })
        }
        onExited: function(exitCode, exitStatus) {
            if (!root.loading) return
            root.loading = false
            if (exitCode !== 0 || exitStatus !== 0) {
                gallery.error = "Theme rejected: " + projectionError.text.slice(0, 500)
                return
            }
            try {
                if (projectionOutput.text.length > 1048576) throw new Error("projection too large")
                let bundle = JSON.parse(projectionOutput.text)
                if (root.alternateReference) {
                    // Reference source was validated by the helper. The altered
                    // projection is validated again by acceptBundle below.
                    bundle = GalleryPreview.alternate(bundle, Runtime.Theme.bundledRounded.name, Runtime.Theme.bundledMono.name)
                }
                if (!themeRuntime.acceptBundle(bundle)) gallery.error = themeRuntime.error
                else gallery.error = ""
            } catch (e) { gallery.error = "Invalid theme response." }
        }
    }
}
