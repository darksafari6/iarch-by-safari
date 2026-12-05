# shell — iArch Shell (the Dynamic engine)

## Purpose

The second engine: a Quickshell configuration that draws the bar, the surfaces and
the panels the Dynamic themes describe. Classic (Noctalia) stays the default until
M5; this tree is selected through `iarch-shell-switch`, which refuses to start it
while the session guard is in place.

98 QML files and 17 JavaScript modules:

| Path | What it holds |
| --- | --- |
| `shell.qml` | The guarded entry point. Four lines, with `IARCH_SHELL_SKELETON_NOT_READY`, because one thing is still missing — see *Not ready*. |
| `ShellCore.qml` | Creates the service objects, the theme runtime, the surface registry and the surface host. |
| `services/` | 46 QML files: the adapter for each system interface, the pure views they feed, the surface host and three `IpcHandler` targets. |
| `components/` | 32 pure-QtQuick components and 11 motion helpers. No Quickshell import anywhere. |
| `runtime/` | `Theme.qml` (every token), `ThemeRuntime.qml` (validate and hot-swap), `SurfaceRegistry.qml`, and the JS validators. |
| `surfaces/` | Boundaries only — seven READMEs. Parts 3 and 4 draw them. |
| `Gallery.qml`, `PreviewShell.qml` | Isolated previews: no session engine, no notification server, no reserved space. |

## Inputs

A validated theme pack and its overrides, read through `iarch/cli/shell_projection.py`;
session state from the adapters; user actions through the three IPC targets.

## Outputs

A layer-shell window per surface on demand, and IPC answers on `iarch.theme`,
`iarch.surface` and `iarch.sound`.

## Verification, and the one thing not ready

`tests/test_shell_qml_engine.py` loads this tree in a real QML engine offscreen:
56 component instances, the theme runtime applying and refusing bundles, and five
harnesses. `pyside6-qmllint` is warning-free over every pure-QtQuick file. See
`docs/PART-REPORT-T2.md`.

`SurfaceWindow.qml` sets `WlrLayershell.namespace` and `WlrLayershell.keyboardFocus`.
Those are attached properties on a `QQuickItem`, and a pure-QML double cannot
provide one, so the window — and therefore `ShellCore` — cannot be constructed
without the Quickshell module and a compositor. That is the single reason the guard
stays: the engine would start and immediately have no surface to draw on. Lifting it
is M1's gate, and it needs a live session to prove `sessionReady`, not a code change.
