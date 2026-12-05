# Dynamic shell components

The pure QtQuick components in `iarch/shell/components/` use the shared defaults
in `runtime/Theme.qml` and do not import shell-specific modules. Buttons expose
standard Qt Quick Controls click, keyboard focus and accessibility behavior;
`Segmented`, `CalendarMonth`, and `TodoList` emit selection signals rather than
running session commands. `CoverArt` accepts local file URLs and optionally the
explicitly allowlisted local notification image providers; it never fetches a
remote album image. `Spectrum` consumes supplied samples and does not run a
visualizer. See `docs/SHELL-SERVICES.md` for the model and service boundaries.

This library is **built and load-tested offline**; nothing about it has been
verified in a live session. Its theme runtime swaps a validated bundle in a real
QML engine and keeps the previous theme when a pack is broken — that is
`tests/test_shell_qml_engine.py`, not a screenshot. A pure QtQuick
gallery previews all component types. `scripts/iarch-shell.sh gallery` launches
an isolated preview with installed dynamic-pack choices through a validating
helper. It does not launch the session shell or own notifications. This preview
is UNTESTED-LIVE; its toolkit integration has only source-level verification.
Each component reads its colours, radii, type and durations from `runtime/Theme.qml`;
none holds a colour of its own (`tools/lint_no_hex_qml.py` enforces it).
The current components pass Qt's QML static lint **warning-free**
(`pyside6-qmllint` over all 32 components, 11 motion helpers and the runtime
files they use — 50 files in total; `tests/test_shell_components.py` asserts it,
with every warning level switched on by name), and they load: every one
of 32 components and 11 motion helpers is built in a real QML engine under
`QT_QPA_PLATFORM=offscreen`, 56 instances across the states that change a code
path, by `tests/test_shell_qml_engine.py` and the gallery harness it drives. That
proves every type, property and binding resolves — it is not a rendering claim.
No frame has been drawn, no shader has run, and pointer, focus and screen-reader
behaviour on a live session remain **UNTESTED-LIVE**.

Four original upstream font binaries are vendored under `assets/fonts/`, with
unmodified OFL licenses beside them and pinned provenance in the generated
third-party notices. The Theme singleton attempts to load them from the repository
layout, prefers the requested available family and falls back to a bundled or system family. The development shell asset link resolves fonts and icons from the checkout; actual font loading and installed placement are UNTESTED-LIVE, and installer integration is still missing.

The Icon component accepts only names in its local allowlist, tints the bundled
SVGs with a Qt Quick effect and falls back to a caller-supplied glyph if an asset
is missing. The icon license and provenance are included in the notices. The
relative asset paths and effect rendering still require live installation testing.

The gallery includes disabled controls, slider and progress boundaries, both
selected and unselected toggles, populated and empty task lists, calendar
selection, and icon fallback. Other pointer and focus states are interactive:
use Tab, Shift+Tab, Space and the pointer to inspect them; the menu and dialog
open on demand. Segmented options expose their selected state as accessible
radio buttons and show keyboard focus. User-provided labels use plain text rather
than rich-text interpretation. This is not yet proof of every component state,
screen-reader behavior or live rendering; those remain UNTESTED-LIVE.

The isolated gallery exposes temporary quality and reduced-motion selectors for
inspecting the current projection; these controls do not persist preferences.
Catalogue and projection helpers time out after ten seconds and ignore late
results. Gallery rendering and interaction remain UNTESTED-LIVE.

`TodoList` emits a requested toggle but displays the last accepted model until
its caller supplies an updated model; this avoids presenting a failed write as
saved. Calendar day controls expose their complete date, selected state and
focus border. Native Qt and screen-reader behavior are UNTESTED-LIVE.

### Spectrum geometry

A dynamic pack may optionally set `visualizer` in its manifest, for example
`{"bar_count": 24, "spacing": "small"}`. The count is restricted to 1–32
(the capture stream has 32 bands); spacing references one of the pack's
validated layout size tiers. Older packs omit it and retain 24 bars with small
spacing. A gallery or caller may still override the component properties. Geometry
and runtime theme switching remain **UNTESTED-LIVE**.
