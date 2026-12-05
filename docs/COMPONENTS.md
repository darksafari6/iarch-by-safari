# Dynamic shell components

The pure QtQuick components in `iarch/shell/components/` use the shared defaults
in `runtime/Theme.qml` and do not import shell-specific modules. Buttons expose
standard Qt Quick Controls click, keyboard focus and accessibility behavior;
`Segmented`, `CalendarMonth`, and `TodoList` emit selection signals rather than
running session commands. `CoverArt` accepts local file URLs and optionally the
explicitly allowlisted local notification image providers; it never fetches a
remote album image. `Spectrum` consumes supplied samples and does not run a
visualizer. See `docs/SHELL-SERVICES.md` for the model and service boundaries.

This library remains **in progress**: its theme runtime and motion helpers have not been verified in a live session. A pure QtQuick
gallery previews all component types. `scripts/iarch-shell.sh gallery` launches
an isolated preview with installed dynamic-pack choices through a validating
helper. It does not launch the session shell or own notifications. This preview
is UNTESTED-LIVE; its toolkit integration has only source-level verification. Styling is subject to future pack-token integration.
The current components pass Qt's QML static lint when that tool is available;
offscreen loads and live interaction remain UNTESTED-LIVE in this environment.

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
