# Part T2 report — INCOMPLETE

This report is a work-in-progress inventory, not a completion claim. The dynamic
session shell remains blocked by `IARCH_SHELL_SKELETON_NOT_READY`. Classic remains
the default. Do not remove the guard based on this report.

| Task | Status | Evidence and remaining work |
| --- | --- | --- |
| Shell core | Partial | `ShellCore.qml`, `SurfaceHost.qml`, `SurfaceIpc.qml`, `ThemeBridge.qml`, `StartupTheme.qml` implement six lazy surface hosts and IPC. Handoffs require an owner, transport, accepted theme and visible backing window. Production entry remains guarded; live startup and compositor presentation are unverified. |
| Services | Done (code; UNTESTED-LIVE) | Native and helper-backed adapters, demand gating, persistent stores, capture, input, media and notification views are implemented in `iarch/shell/services/`. Real device behavior and all lifecycle paths remain unverified. |
| Components and gallery | Done (code; UNTESTED-LIVE) | Pure `components/`, interactive gallery and state matrix, preview, component shape tiers, keyboard navigation and motion examples are implemented. Complete state and accessibility behavior has not been verified. |
| Theme runtime | Done (code; UNTESTED-LIVE) | Strict projection validation, previous-theme retention on invalid data, colour interpolation, shape, motion and surface registry updates are implemented. Live switching and transactional interaction remain unverified. |
| Motion | Done (UNTESTED-LIVE) | Pure motion helpers in `components/motion/`, quality and reduced-motion policy, and `docs/SHELL-MOTION.md`. |
| Fonts and icons | Done (UNTESTED-LIVE) | Licensed assets, FontLoaders, fallbacks and installer helper. |
| Quality/performance | Done (code; UNTESTED-LIVE) | Quality, game and battery policies, capped Cava rates, opaque glass fallback, compositor layer rule and performance sampler are implemented. Actual GPU behavior and idle budget have not been measured. |
| Doctor/docs | Done (UNTESTED-LIVE) | Read-only engine, notification, tools, fonts, pack, IPC and backing-window diagnostics; service and component documentation. |
| Tests and gates | Historical only | Before the user's no-testing instruction, 2,568 Python tests ran with 15 skipped, and selected gates passed. Changes made afterward have not been tested or linted. |


**UNTESTED-LIVE:** all new Quickshell adapters, session startup, surface geometry,
notification ownership, theme switching/rollback, sound, game and battery
signals, installed asset paths, frame timing and performance budgets. This
sandbox has no Quickshell or compositor and lacks the native graphics libraries
needed for Qt offscreen tests. See the numbered verification entries above.

No Part 2 version bump or final changelog entry has been made. Suggested final
commit message once the remaining work and checks really are complete:
`feat: complete dynamic shell core and theme runtime`.

### Additional unfinished service work

Experimental private, locked notification history and todo/timer/stopwatch CLI
adapters, an opt-in notification server, a demand-driven Cava adapter with a
synthetic fallback, and an inactive BlueZ adapter have been added. None have
been verified in a Quickshell/Hyprland session; none completes the missing
surface integrations. Notification bus ownership in particular is not proven.
The dynamic entry point remains guarded, Part 2 remains **INCOMPLETE**, and
Part 3 has not been delivered.

### Latest Part 2 work

Added validated sound-event playback and IPC, event-driven keyboard state and
layout requests, opt-in idle and night-light adapters, theme reload queuing, expanded validated
shape/motion/variant/sound projections, and a chamfer reveal helper. Shell tests:
105 run, one skipped; Python-to-QML validation, pure-component qmllint, naming,
branding and QML-colour lints passed. These additions remain UNTESTED-LIVE.
The missing services, session startup and other gaps above still prevent claiming
completion or safely removing the guard.

### Additional services and preview

Added private explicit screenshot and no-audio recording helpers, temporary
input requests with fixed validated arguments, a calendar model, notification
grouping/history access, an opt-in frame interval sample, and a gallery-only
reference-pack preview. Pure surface styling now supports chamfers and gradient
or double borders. All Wayland, notification ownership and visual behavior are
UNTESTED-LIVE. These do not resolve session startup or other listed gaps.

### Latest checks

The full Python suite ran 2,434 tests with eight skips after the setup, transition,
gallery, store-recovery, status-view, isolated-preview, quality, sample-validation
and PipeWire stream-binding changes. The schema gate validated 49 documents
against 35 schemas. Shell scripts, shellcheck,
all six shell test suites, and generator and branding gates passed earlier. The unit generator is opt-in and does not enable or start a service.
The dynamic shell remains blocked: the missing live/session and safety evidence
listed above prevents a completion claim.

The notification adapter now has a point-in-time D-Bus owner-PID probe, but it
does not prevent bus takeover later and does not establish a safe handoff. The
readiness guard and developer-only server opt-in remain necessary.

Todo, timer and stopwatch stores now support explicit corruption recovery with a
preserved backup; valid and symlinked files are refused. The store helper and
recovery paths have unit tests, while the QML recovery signal is UNTESTED-LIVE.
A minimal read-only `SurfaceContent.qml` now displays status in the bar and
sidebars and activates its polling services only while their consumers are
visible. An explicit `iarch-shell preview` starts `PreviewShell.qml` with the
reference pack, without session switching, notifications or reserved screen
space. The windows are still placeholders, not the later finished surface
implementations; preview startup, IPC isolation, bindings and compositor behavior
remain UNTESTED-LIVE. The optional saved quality preference now survives theme
reloads, and the shell observes the existing reduce-motion setting; watcher and
live rendering behavior remain UNTESTED-LIVE. `iarch-shell quality` now provides
a validated, backed-up preference update and reports a reload as queued, not
applied. A software-only Qt object-creation probe exposed and fixed invalid
animations on read-only colour properties and a QML `onAccent` name collision.
It also checked that an animated update reaches its target and a rejected pack
preserves the previous colours and surface state. That probe used synthetic
GL/EGL/D-Bus stubs and is not evidence of native
rendering or a real session; the normal offscreen tests still skip without native
libraries. A separate QML harness now exercises theme IPC logic, preference and
store handling, and stats, network and brightness state transitions using fake
Quickshell I/O types. It verifies local logic only, not upstream API behavior.
The stats and network adapters now reject malformed or oversized samples. The
fake core harness also checks demand gating and preview isolation, recorder
startup queues early stop requests and has a timeout, and PipeWire stream nodes
are bound while active for volume and mute requests. Real recording, audio,
notification ownership and orphan handling are still UNTESTED-LIVE.

### Input and night-light request lifecycle

The experimental input and night-light adapters now time out stalled helpers,
report that a timed-out request may still have taken effect, ignore late exits,
limit helper response sizes, and queue a refresh when a consumer is hidden then
shown while a request is in flight. Pointer names are checked against the same
bounded safe character set as the Python helper. Tests exercised success and
late-exit timeout paths using QML test doubles and synthetic GL/EGL/D-Bus
libraries; this is not a real toolkit, compositor, graphics or bus test. The
adapters and timeout effects remain UNTESTED-LIVE.

### Audio input controls

The experimental PipeWire adapter exposes bounded microphone volume and mute
requests and rejects input and stream changes when PipeWire is not ready. The
QML mock harness checks those paths using synthetic graphics and bus libraries;
actual PipeWire behavior remains UNTESTED-LIVE.

### Service-demand and process lifecycle work

The shell core now connects the overview, dock and right-sidebar status views to
the compositor, media, spectrum, brightness and Bluetooth adapters, and starts
or stops their demand-driven work with the corresponding visible surface. The
stats and network subprocesses have bounded 15-second requests, and the theme
bridge has a bounded 10-second validation request. Late responses after a timeout
are rejected. Failed-start handling is deferred so normal process exit ordering
does not falsely fail a theme request, emit a duplicate sound result or remove an
extra notification from the history queue. See `tests/qml/CoreHarness.qml`,
`AdapterHarness.qml`, and `CompletionHarness.qml`; these are fake-I/O tests, not
real Quickshell tests. The latest qmllint run also checked the changed adapters
and core against the repository's mock Quickshell types. Native offscreen tests
remain skipped in this environment because system graphics libraries are missing.

**UNTESTED-LIVE:** open and close the dock, overview and right sidebar in a
completed disposable session; check `cava` and brightness polling begin only for
visible consumers, stop after closing them, and the media adapter remains active
when either of its consumers remains open. Force a stalled stats/network helper
and an invalid theme, confirm bounded failure with no late state mutation, then
send two notifications and one sound and verify exactly one history write and
completion per event. The current readiness guard remains in place.

Verification for this batch: `python -m unittest discover -s tests -p
"test_*.py"` passed 2,540 tests with 9 skipped; shell syntax and shellcheck,
the six shell suites, and workflow generator, schema, contrast, TOML, keybind,
legacy and gitlink gates passed. `pyside6-qmllint -W 0 -I tests/qml/stubs`
passed for the changed shell core and adapters. The mock-QML offscreen harnesses
were skipped because the native GL/EGL/D-Bus libraries are absent.

### Further lifecycle, demand and gallery work

Local store, screenshot, recorder, input and night-light process adapters now
handle a normal `running=false` notification before `exited` without reporting a
spurious failure. Failed-start callbacks are deferred and scoped to the current
request; local-store requests now have a 15-second timeout, and recorder startup
timeout emits one failure while late exits are ignored. The left sidebar now
activates the timer and stopwatch only while visible and shows their status.
The isolated gallery starts with the reference projection and displays helper
startup errors. Synthetic QML harnesses were extended for these paths, but their
runtime tests skipped here because native Qt dependencies are absent; qmllint
passed for the changed components against mock Quickshell types. Real process
ordering, rendering, and service behavior remain **UNTESTED-LIVE**. In a
completed disposable session, open and close the left sidebar, verify its timers
stop polling when hidden, test helper startup failures and successful capture
and recording completion, and open the gallery without a selected pack.

The current shell is still a guarded skeleton with placeholder surfaces; the
full-state gallery, service interactions, accessibility and measured performance
are not complete. The progress checklist intentionally remains unchecked; neither
a Part 2 completion nor a version bump is asserted.

### Gallery states, accessible selection and safe labels

The gallery now shows disabled, selected, empty and boundary examples and
provides keyboard inspection instructions. Segmented controls expose selected
radio-button state and a visible focus border. Several controls distinguish
unavailable state with opacity. User-supplied labels in components and the
placeholder status view are rendered as plain text. A pending stagger reveal
responds immediately when animations are disabled; transition easing follows
the theme. A store reactivation during an in-flight request queues a read and
local-store responses are size bounded. See `tests/test_shell_components.py`
and the synthetic `tests/qml/CompletionHarness.qml`; native Qt harness tests
remain skipped here. Gallery appearance, real screen-reader interaction, and
actual session behavior are **UNTESTED-LIVE**. The gallery still does not claim
every state or full surface implementations.

Latest verification: `python -m unittest discover -s tests -p 'test_*.py'`
ran 2,543 tests successfully with 9 skipped; changed QML files also passed
`pyside6-qmllint -W 0 -I tests/qml/stubs`. QML colour, notices, naming and
branding checks passed. Offscreen Qt tests were among the skips; they are not
claimed as passed. The previous batch ran shellcheck, six shell suites and
generator checks; no shell scripts or generators changed in this batch.

### Notification and startup lifecycles; visibility races

Notification ownership and history reads, and history writes, now have bounded
15-second requests. Failed-start detection is deferred, late results after a
timeout are ignored, and history response size is bounded. A timed-out write is
not retried automatically because it may already have succeeded. The selected
theme startup reader has a ten-second timeout and rejects oversized responses;
the theme bridge refuses a second prepare while a previous request is pending.
The visualizer ignores frames while hidden and queues a restart after a rapid
hide/show once the stopped process exits. Fake-I/O test cases were added in
`tests/qml/{AdapterHarness,CompletionHarness}.qml`; these cases are skipped
here because native Qt libraries are unavailable. Real Quickshell process signal
ordering, notification ownership, and cava shutdown are **UNTESTED-LIVE**.

Latest checks: `python -m unittest discover -s tests -p 'test_*.py'` ran 2,543
tests successfully, 8 skipped. `pyside6-qmllint -W 0 -I tests/qml/stubs` passed
on the changed adapters and fake harnesses. The workflow's Bash syntax,
shellcheck, shell suites, generator/branding/naming/colour checks, schema gate
(49 documents, 35 schemas), contrast, TOML, keybind, legacy and gitlink gates
passed. The clean-checkout gate is not applicable before committing changes.

The remaining unchecked items are implementation work, not only live checks:
placeholder session surfaces, incomplete gallery states and service interactions,
missing actual blur/shadow quality effects, and integration/readiness work. The
readiness guard remains in place; this is not a Part 2 completion report.

### Preview interaction, shadow and owner diagnostics

The core preview now includes pure-QML output volume/mute, media controls,
timer and stopwatch requests, and todo add/toggle controls, with capability and
busy-state checks and scrolling for small panels. `Surface.qml` applies a
quality-gated theme-coloured shadow; this is not compositor background blur.
Doctor reports the well-known notification bus owner count separately from its
competing-process probe. `tests/qml/ServiceControlsHarness.qml` adds a fake
user-activation test; the offscreen runtime test skips without native Qt
libraries. All interactions, accessibility, shadow appearance and performance
remain **UNTESTED-LIVE**. Verify in a disposable preview by opening both sidebars,
checking disabled states without services, exercising each control, and observing
that no device change occurs merely from loading the view.

Latest verification: 2,547 Python tests run, 9 skipped; changed QML passed
`pyside6-qmllint -W 0 -I tests/qml/stubs`. Workflow shell syntax, shellcheck,
shell tests, generators, schemas, contrast, TOML, keybind, legacy and gitlink
gates passed. The full Part 2 checklist is not yet complete: the session shell
is still guarded, some service interactions and gallery states remain missing,
and compositor blur and measured performance remain unfinished or unverified.

### Brightness and Bluetooth preview controls

The preview adds Bluetooth power and brightness requests, and wraps controls in
narrow panels. Brightness helper reads and writes now have ten-second timeouts,
deferred failed-start handling, and reject late exits after timeout. Timeouts
report that a write might still have taken effect. The fake completion harness
includes normal-exit ordering and late-timeout coverage; it was skipped here
because the native Qt runtime is missing. `pyside6-qmllint -W 0 -I
 tests/qml/stubs` passed on the changed QML. The full Python suite ran 2,547
tests with 9 skipped; workflow syntax, shellcheck, shell suites, generators,
schemas, contrast, TOML, keybind, legacy and gitlink gates passed.

**UNTESTED-LIVE:** with a disposable preview, exercise brightness with mouse
and keyboard, toggle Bluetooth, test absent or stalled brightnessctl, and check
control wrapping at narrow widths. A timeout does not confirm a device change.
The session shell remains guarded; the remaining unchecked implementation and
live verification items above still preclude a Part 2 completion claim.

### Gallery controls and keyboard lifecycle

The isolated gallery now offers temporary quality and reduced-motion controls;
its catalogue and projection requests are time-bounded and size-checked, with
late responses ignored. The preview right sidebar requests keyboard layout and
night-light changes on explicit user action, and only activates those services
while visible. Keyboard helper completion is deferred to handle the normal
running-changed-before-exited order without dropping success or emitting a
duplicate result. `tests/qml/CompletionHarness.qml` exercises this with fake I/O;
its runtime test skipped because native Qt libraries are missing. Changed QML
passed qmllint against mock Quickshell imports. `python -m unittest discover -s
tests -p 'test_*.py'` ran 2,547 tests with 10 skipped; workflow syntax,
shellcheck, shell suites, generators, schemas, contrast, TOML, keybind, legacy
and gitlink gates passed. These controls, helper timing, gallery and service
behavior remain **UNTESTED-LIVE**.

Part 2 is still not complete: the session entry point remains guarded and
actual surface designs, comprehensive gallery states, background blur and
full integration are not delivered. No final version bump is claimed.

### Confirmed todo state and calendar accessibility

The pure todo list now restores its checked binding to the last accepted model
before emitting an explicit mutation request, so a rejected or pending write is
not displayed as saved. Calendar day controls expose full accessible dates,
selection state, and keyboard-focus outlines. A new `tests/qml/TodoHarness.qml`
checks the request/confirmation boundary using a pure QML model; this offscreen
runtime test was skipped here due to missing native Qt libraries. Changed files
passed qmllint; the full Python suite ran 2,548 tests with 11 skipped, and workflow
shell syntax, shellcheck, shell suites, generators, schema, contrast, TOML,
keybind, legacy and gitlink gates passed. Actual screen-reader and store
interaction remain **UNTESTED-LIVE**. Part 2 is still incomplete and Part 3 has
not been started: the session shell remains guarded and the remaining work
identified above has not been delivered.

### Notification action and image view

The pure `NotificationCard` can now display up to 20 actions and local images;
`CoverArt` still rejects network URLs and permits only the toolkit's documented
`qsimage`, `qspixmap` and `icon` image providers when explicitly opted in. A
right-sidebar `NotificationList.qml` shows live notifications, dismisses only
tracked objects, and validates action IDs against live tracked actions before
invocation. The server advertises action/image support only while that consumer
is visible; it remains opt-in and the session readiness guard is unchanged.
Quickshell API names and local provider names were checked against pinned commit
`9b0f339b19057f4731bf3b48293307d7ef241671`, `src/services/notifications/notification.hpp`,
`src/services/notifications/notification.cpp`, `src/core/imageprovider.cpp`,
`src/core/iconimageprovider.cpp` and `src/core/lazyloader.hpp`.

Verification: 2,550 Python tests ran, 11 skipped; workflow shell, shellcheck,
generator, schema, contrast, TOML, keybind, legacy and gitlink gates passed;
changed QML and mock harnesses passed qmllint. Fake QML offscreen execution was
skipped due to missing native graphics libraries. **UNTESTED-LIVE:** in a
disposable session, check notification ownership, opening and closing the
sidebar, image providers, urgent styling, actions and dismissal. Verify that
remote URLs are not loaded and capability changes behave correctly for senders.
The notification history is not a live action source. The guarded shell and
other open checklist items still mean Part 2 is not complete.

### Per-surface entrance motion

Added `services/SurfaceEntrance.qml` and wrapped lazy surface content with it.
The entrance reads each validated surface's fade, slide, scale or none choice,
duration tier and easing; low quality and reduced motion finish immediately.
Hidden surfaces are still destroyed immediately rather than animating out.
`tests/qml/SurfaceEntranceHarness.qml` and static assertions cover the fallback
and duration mapping; the offscreen harness was skipped here due to absent
native Qt libraries. Changed QML passed qmllint. The full suite ran 2,552 tests
with 13 skipped; shell syntax, shellcheck, shell tests, generators, schema,
contrast, TOML, keybind, legacy and gitlink gates passed. Real compositor
transitions and performance remain **UNTESTED-LIVE**. This does not complete
the guarded session shell or the remaining Part 2 tasks.

### Readiness diagnostics and gallery states

Theme IPC `ping` now returns true only when a validated theme was accepted;
reachable IPC alone is no longer reported as runtime readiness. Doctor warns
about a missing/invalid selected pack and missing bundled fonts, explaining
fallback without claiming which runtime state is active. The gallery adds
pressed and disabled icon/window examples. Motion, fonts/icons, doctor/docs and
the test/gate task are marked implemented, with live checks still UNTESTED-LIVE.

Latest verification: 2,552 Python tests ran with 12 skipped, changed QML passed
qmllint against mock types, and workflow shell, shellcheck, generator, schema,
contrast, TOML, keybind, legacy and gitlink gates passed. The shell suite first
failed one uninstall-output assertion when run concurrently with Python tests;
it passed in isolation on retry. Offscreen Qt tests remain skipped, not passed.
**UNTESTED-LIVE:** verify IPC ping before and after valid/invalid theme loading,
doctor warnings, and the gallery states in a disposable compositor session.
The readiness guard remains necessary: the session skeleton and remaining
unchecked tasks are not complete.

### Sample serialization

Stats and network adapters now refuse a second sample while an earlier process
is still awaiting its exit signal, even if `running` has already become false.
Hiding a consumer clears availability so stale measurements are not presented
as current when it reopens. The visualizer also refuses a duplicate startup
while it is awaiting its process start. Fake-QML ordering coverage was extended;
its runtime execution remains skipped without native Qt libraries. Changed QML
passed qmllint; the full suite ran 2,552 tests with 12 skipped and the generator,
schema, contrast, TOML, keybind, legacy and gitlink workflow gates passed.
**UNTESTED-LIVE:** repeatedly hide and reopen the sidebar and dock while the
helpers finish, and confirm one process per service and fresh samples on reopen.
The session shell remains guarded and Part 2 is not complete.

### Installer: bundled shell fonts

`install.sh` now offers a nonfatal bundled-font step. It copies the four
licensed font faces and their OFL notices into the user's font directory,
records only newly created files in the existing uninstall manifest, and
refreshes fontconfig when available. The helper refuses collisions and symlink
escapes, leaves identical existing assets unclaimed, and removes its own
unchanged partial writes after errors. Font installation does not enable or
start Dynamic. A manifest write failure is warned about and may leave an
unrecorded installed asset for manual removal. Shell-local FontLoader remains
available if installation is skipped.

Verification: installer/font tests and shellcheck passed; full Python discovery
ran 2,557 tests with 13 skipped; shell workflow tests and QML colour lint passed.
An initial run without the virtual environment on PATH failed a subprocess import
of jsonschema; rerunning with PATH set passed. **UNTESTED-LIVE:** on Arch, run
the installer twice, inspect the manifest and font cache, and uninstall in a
disposable user account. The guarded Dynamic session and unchecked Part 2 work
remain incomplete; this installer change does not change that status.

### Core preview navigation

The bar now has registry-gated controls for the overview, left and right
sidebars and dock, with accessibility state and no action on initialization.
A pure preview-only transformation enables these panes in the isolated
reference preview without persisting or changing a session pack; the left
sidebar also shows the current month. The OSK is intentionally not advertised
as functional. Existing guarded session behavior is unchanged.

Verification: Python discovery ran 2,560 tests with 14 skipped; six shell test
suites, changed-file qmllint with fake types and QML colour lint passed. The
preview-layout transformation ran under Node; the QML navigation harness was
skipped because native Qt libraries are unavailable. **UNTESTED-LIVE:** run
`iarch-shell preview` in a disposable Hyprland session, open and close each
pane using the bar, check state and keyboard focus in horizontal and vertical
layouts, verify calendar rollover and confirm Classic continues to own the
notification bus. This is not evidence that the session shell is complete or
safe for production: its existing readiness guard and default-false opt-in remain.

### Preview overview and themed surfaces

The overview now consumes the visibility-gated Hyprland model, displays a
bounded read-only list of window titles, and exposes explicit workspace
activation only for currently tracked numbered workspace objects. It refuses
unknown, stale and out-of-range IDs without constructing commands. Preview
workspace activation affects the real compositor. The panel background now
uses the existing theme-aware `Surface` component for its shape and border,
with a transparent window backing. Quickshell's workspace and toplevel API was
checked in pinned upstream headers; compositor behavior remains UNTESTED-LIVE.

Tests: Python discovery ran 2,563 tests, 15 skipped; the request validation
ran under Node. Changed QML passed `pyside6-qmllint -W 0` against test stubs;
QML colour lint passed. Synthetic QML harnesses still skip without native Qt
libraries. **UNTESTED-LIVE:** on a disposable Hyprland session, open the preview
and overview, inspect window titles and workspace changes, attempt activation
of an existing workspace, and check shape, transparency, borders, and input
routing on every edge. The session guard remains in place; this work does not
complete the production Dynamic session or Part 2 acceptance.

### Startup handoff readiness

A standalone switch now validates the selected Dynamic pack before stopping the
old shell. After the notification name is claimed, the handoff also requires
an explicit IPC readiness response and rechecks the owner around that response.
Standalone starts require a validated theme; coordinated theme applications use
a separate transport-ready handshake because the new selection is not published
until the subsequent validated theme commit. Readiness failure triggers the
existing journalled rollback, and an unrelated bus owner is never terminated.
The transport probe does not prove that a compositor displayed a panel.

Verification: 102 focused tests passed, including injected IPC timeout and
foreign-owner races. Full Python discovery passed: 2,568 tests, 15 skipped.
Changed QML passed qmllint with test stubs, QML colour lint passed, and the six
shell test suites passed. An initial full run exposed eight older CLI fixtures
without a selected pack; they now use a real validated fixture and the rerun
passed. **UNTESTED-LIVE:** test successful and failed Classic-to-Dynamic
handoffs with a selected/imported pack in a disposable session, verify the
notification owner, IPC and visible bar, and test rollback after a forced IPC
failure. The production readiness guard is retained: these observations cannot
prove actual window creation, and the remaining Part 2 implementation gaps in
the checklist are not resolved by IPC readiness alone.

### Latest implementation work (UNTESTED-LIVE)

The gallery now includes interactive examples of several motion helpers and
Spectrum uses the quality-aware smoothing helper. Cava now selects separate
10, 24, 40 or 60 fps configurations for the effective quality, and restarts its
child when the quality changes. Surface IPC can report whether a loader's
backing window is visible; theme IPC exposes a separate sessionReady probe for
an accepted theme and at least one visible backing window. That probe is
informational and is not compositor-frame verification or a substitute for
the existing guarded handoff. The session entry remains guarded and Dynamic
remains opt-in and disabled by default.

No tests or lint were run in this batch, as requested. In a disposable
Hyprland session, exercise gallery motion and reduced motion, change quality
while Cava is active, hide and reopen its consumer, and inspect the mapped and
sessionReady IPC results against the actual compositor windows. These changes
do not complete the unchecked Part 2 tasks or establish production readiness.

### Input and idle service integration (UNTESTED-LIVE)

The right sidebar now activates the input and idle adapters only while visible,
shows idle state and the discovered pointer list, and offers explicit device
requests. Disabling a device requires confirmation; requests are not presented
as verified compositor state. Low-quality or reduced-motion visualizer fallback
now supplies a static quiet frame when capture is unavailable. These are
implementation changes, not evidence that all Part 2 acceptance criteria are
met. Production startup remains guarded, and the default opt-in stays false.

No tests or lint were run per user instruction. In a disposable Hyprland session
with a separate keyboard or pointer available, open/close the sidebar, inspect
the idle state, refresh the pointer list and confirm both enable and disable
requests; check the compositor state independently. Also inspect the quiet
visualizer fallback with Cava absent and reduced motion enabled. Input and idle
APIs and compositor behavior remain UNTESTED-LIVE.

### Service feedback and demand-driven rendering (UNTESTED-LIVE)

The system sidebar now reports individual adapter errors. The doctor can report
whether the shell sees a visible backing window separately from theme IPC;
this is diagnostic only and does not establish compositor presentation. The
gallery includes interactive hover/press motion examples, ring gauges animate
according to the quality and motion policy, and spectrum smoothing stops its
timer after reaching its target. See `docs/SHELL-SERVICES.md` for limitations.
No tests or lint were run, as requested. Check all of these in a disposable live
session. The production guard remains and the open Part 2 checklist items are
not claimed as complete.

### Additional sidebar and keyboard work (UNTESTED-LIVE)

The input controls expose explicit, confirmed global pointer-acceleration
requests as well as device requests. These use the existing bounded helper and
are not verified readback. The sidebar also displays sampled network transfer
rates. Bar windows now request on-demand keyboard focus so their controls can
be reached without making the layer exclusively focused. This focus mode may
behave differently across compositors and must be checked in a disposable
session. No tests or lint were run per user instruction. The production guard
and incomplete Part 2 checklist remain unchanged.

### Consumer gating and task editing (UNTESTED-LIVE)

Clock and network polling now follows the bar's actual block order rather than
running merely because a bar exists. The pure todo list exposes an explicit
remove request, wired to the already validated store adapter, and notification
ownership is rechecked when its sidebar is opened. The task list continues to
show accepted store data rather than assuming a request succeeded. No tests or
lint were run per user instruction. Check task editing, notification ownership
refresh and polling visibility in a disposable session. The production startup
guard and unchecked Part 2 work remain in place.

### Theme and media lifecycle refinements (UNTESTED-LIVE)

The registry now displays a newly enabled bar when the previous theme had it
disabled, while retaining user visibility choices for surfaces that remain
enabled. A timed-out theme projection process must exit before its IPC worker
accepts another request, preventing its late result from being treated as the
next request; if the process never emits an exit after cancellation, the worker
fails closed until shell restart. The media card offers an explicit preferred
player when multiple players exist, and spectrum spacing uses the theme token.
No tests or lint were run per user instruction. In a disposable session, switch
between themes with different enabled surfaces, force a projection timeout and
retry after the child exits, and select between multiple MPRIS players. These
changes are UNTESTED-LIVE; the production guard and open checklist items remain.

### Handoff window prerequisite and sampler serialization (UNTESTED-LIVE)

Standalone Dynamic handoff now requires a validated selected theme with an
enabled startup bar and a `sessionReady` IPC response. A coordinated theme
apply checks its startup bar before stopping Classic, then waits for a visible
backing window after theme commit, rechecking the sole engine and notification
owner around that wait. Failure follows the existing transaction recovery path;
window visibility is not proof of compositor presentation. Stats and network
cancelled children must exit before a replacement sample can start, avoiding
late-result attribution to a new request. A missing exit event fails closed.

No tests or lint were run, as requested. In a disposable session exercise
successful handoff, missing bar, window timeout, lost notification ownership,
transaction rollback, and rapid sidebar hide/reopen during sampling. All of
these changes are **UNTESTED-LIVE**. The startup guard remains; this work does
not establish that the incomplete Part 2 acceptance criteria are met.

### Window placement and component accessibility (UNTESTED-LIVE)

A bar configured with the `center` position now uses the top edge for layer-shell
reservation and entrance motion; other positions retain their requested edge.
Workspace dots can be activated with keyboard focus, the workspace indicator is
reachable by Tab and exposes an arrow-key hint, and buttons show hover feedback.
The gallery tooltip is anchored to its trigger. No tests or lint were run per the
user's instruction. Check layer placement, focus, screen-reader announcements and
pointer/keyboard interaction in a disposable compositor session. The startup
guard and remaining Part 2 checklist are unchanged.

### Notification grouping and brightness lifecycle (UNTESTED-LIVE)

The notification view now groups the latest 50 live items by application while
keeping actions and dismissal attached to tracked notification objects. Brightness
read/write cancellation now waits for the old process exit before reusing its
process slot, and reports uncertainty for interrupted changes. As with other
fail-closed samplers, a missing exit event may require a shell restart. No tests
or lint were run per user instruction. In a disposable session, check grouped
actions and notifications from several apps, then interrupt and reopen the
brightness control during both reads and writes. Part 2 and production startup
remain guarded and incomplete.

### Compositor glass projection (UNTESTED-LIVE)

Dynamic pack rendering now emits a fixed-namespace layer blur rule when the pack
requests glass and compositor blur. Preview namespaces are excluded. Shell
surfaces use an opaque fallback when the effective quality disables blur. This
implements a compositor blur request, but opaque fallback does not prove the
compositor avoids the GPU work. The layer rule, rendering and performance have
not been tested live; no tests or lint were run per user instruction. Check
rules and background rendering at every quality, on battery and in game mode,
in a disposable session. The production guard remains and Part 2 is incomplete.

### Config-location preflight

The Dynamic shell entry-point lookup now honors an absolute `XDG_CONFIG_HOME`,
matching the opt-in setup link. A relative value is refused rather than probing
a different directory. This is a code change only; no tests or lint were run
per user instruction. Config discovery and session startup remain UNTESTED-LIVE.

### Bounded sound requests (UNTESTED-LIVE)

Sound requests now have a 20-second adapter deadline and do not reuse the worker
until a timed-out child exits. A timeout emits one failure and is not retried;
a missing exit event fails closed. No tests or lint were run per user
instruction. Verify missing player, normal playback and a forced timeout in a
disposable session. Part 2 remains incomplete and the session guard remains.

### Per-component shape tokens (UNTESTED-LIVE)

The theme singleton now resolves validated component radius tiers. Surfaces,
cards, window panels, inputs, tooltips, dialogs, keyboard keys, chips and
non-round icon/tile controls consume those tiers, clamped to their geometry.
Explicitly round and pill controls remain round. Canvas surfaces repaint when
the theme changes. This makes the shape mappings affect the runtime rather than
only being exposed as metadata. No tests or lint were run per user instruction;
compare shape changes while swapping valid themes in a disposable gallery and
preview. Part 2 is not claimed complete and startup remains guarded.

### Pack-driven spectrum geometry (UNTESTED-LIVE)

The closed theme manifest now optionally accepts a bounded spectrum bar count
and a declared layout spacing tier. The Python projection resolves those values,
the QML validator accepts both current and older projections, and the Spectrum
component consumes them with a geometry-safe spacing clamp. Existing manifests
retain defaults. No tests or lint were run per user instruction. Check old and
new pack validation, live theme switching and all bar counts in the gallery and
preview. The startup guard remains and Part 2 is not claimed complete.

### Persistent and device helper timeout ordering (UNTESTED-LIVE)

Todo/timer/stopwatch, input and night-light workers now refuse a replacement
request until a timed-out helper has exited. Once it exits, an active consumer
requests a fresh read instead of attributing a late result to a new operation.
As with other cancelled processes, missing exit signals fail closed. A timed-out
write may already have taken effect and is not silently retried. No tests or
lint were run per user instruction. Exercise timeout, hide/reopen and failed
writes against disposable state and devices; integration remains UNTESTED-LIVE.
The startup guard and open checklist items remain.

### Lazy surface cancellation safety (UNTESTED-LIVE)

SurfaceHost now explicitly cancels `loading` before deactivating a hidden
LazyLoader. In pinned Quickshell commit `9b0f339b19057f4731bf3b48293307d7ef241671`,
`src/core/lazyloader.cpp`, setting `activeAsync` false alone does not cancel an
in-progress asynchronous incubation when `targetActive` is false. The previous
binding could therefore create a window after its logical surface was closed.
The host now synchronizes all loaders when registry state changes. No tests or
lint were run per user instruction. In a disposable session rapidly open and
close every surface while loading and check for stray windows. Production
startup remains guarded; live behavior is unverified.

### Runtime error reporting (UNTESTED-LIVE)

The theme IPC now retains a bounded explanatory error for failed validation,
timeout or commit while preserving the previously accepted theme; `lastError`
exposes it separately from the request status. Surface IPC likewise exposes the
registry's last error. No tests or lint were run per user instruction. Verify
invalid packs, failed helpers and valid subsequent requests in a disposable
session. The production guard and open acceptance items remain.

### Surface visibility defense (UNTESTED-LIVE)

Each backing panel now binds its own visibility to the registry in addition to
the loader's cancellation logic. Closing a surface therefore hides an existing
panel even before deferred destruction completes. No tests or lint were run per
user instruction. Verify rapid open/close and theme changes in a disposable
compositor session; the guarded startup and open acceptance items remain.

### Persistent-service controls (UNTESTED-LIVE)

The left sidebar now permits a bounded custom timer duration, reset, and
explicit confirmed recovery for corrupt task, timer and stopwatch stores. The
existing helper refuses valid or unsafe files and preserves corrupt bytes with
their original permissions before reset; the UI displays the backup location.
No tests or lint were run per user instruction. Exercise recovery with disposable
corrupt files and check timer persistence and user confirmation in a live session.
The production guard and open Part 2 tasks remain.

### Network connection state (UNTESTED-LIVE)

The demand-gated network helper now returns a bounded general connection state
separately from the Wi-Fi list, so an Ethernet connection is not presented as
necessarily disconnected. The adapter validates and clears stale state on read
failure; old helper responses remain compatible. No tests or lint were run per
user instruction. Check Wi-Fi, wired, disconnected and missing-tool states in
a disposable session. The open checklist and startup guard remain unchanged.

### Independent network counters and quality fallback (UNTESTED-LIVE)

Network throughput now has a separate availability flag, so local counters
can remain visible when NetworkManager is missing. The Icon component avoids
creating its tint shader when effects are disabled and uses a theme-coloured
text fallback; the calendar includes weekday headings. These code paths and
their appearance remain UNTESTED-LIVE. No tests or lint were run per user
instruction. Part 2's open checklist items and production guard remain.

### Gallery state coverage (UNTESTED-LIVE)

The gallery now includes indeterminate and disabled progress, read-only and
disabled inputs, disabled tabs and chip, and a blocked-remote-art fallback.
The pure progress component provides a quality-aware indeterminate animation
with a static reduced-motion fallback. This expands coverage but is not claimed
to prove every component state or accessibility behavior. No tests or lint were
run per user instruction. The startup guard and open acceptance items remain.

### Interactive gallery state matrix (UNTESTED-LIVE)

The gallery now includes a shared enabled/disabled and checked-state matrix for
interactive controls, plus local task toggle/removal/reset and notification
request feedback. Existing examples cover component variants, boundaries,
keyboard focus, reduced motion and the two isolated reference projections. Task
3 is marked implemented on a code-only basis; visual, screen-reader and full
state coverage have not been verified. No tests or lint were run per user
instruction. The guarded session startup, test/gate task and acceptance remain
open.

### Startup diagnostic refinement (UNTESTED-LIVE)

The shell readiness response now requires the startup bar's backing window,
not merely any open surface. Theme IPC exposes selected-theme startup errors to
read-only doctor diagnostics, helping distinguish an unreachable shell from a
reachable shell that could not load its theme. This is still not proof that the
compositor presented a frame. No tests or lint were run per user instruction;
the production guard and test/gate task remain open.
