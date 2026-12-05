# Part 2 progress — shell core and runtime

- [ ] Task 1: shell skeleton, IPC, lazy surfaces, launcher and opt-in autostart
- [x] Task 2: service adapters and visibility-gated polling (implemented; UNTESTED-LIVE)
- [x] Task 3: pure QtQuick components and interactive state gallery (implemented; UNTESTED-LIVE)
- [x] Task 4: validated theme runtime and hot swap (implemented; UNTESTED-LIVE)
- [x] Task 5: motion helpers and reduced-motion fallbacks (live rendering UNTESTED-LIVE)
- [x] Task 6: licensed fonts and icons (loader and fallback implemented; live rendering UNTESTED-LIVE; installer copying is Part 7)
- [x] Task 7: quality, performance and battery behavior (implemented; budget and GPU behavior UNTESTED-LIVE)
- [x] Task 8: doctor and documentation (live session probes UNTESTED-LIVE)
- [ ] Task 9: tests and repository gates (historical checks passed before later changes; not rerun per user instruction)
- [ ] Acceptance review and report

Existing experimental implementation and outstanding items are inventoried in
`docs/PART-REPORT-T2.md`. Live behavior remains UNTESTED-LIVE; the session
readiness guard is not removed without implementing its safety requirements.

Latest code batch: connected visible core consumers to demand-gated adapters,
added subprocess timeouts and deferred completion handling, and added mock QML
harness coverage. The boxes above remain unchecked until their full criteria are
implemented and verified as described in the report.

- Further Part 2 work covers deferred process failures, store timeout, left-sidebar demand and gallery startup; see `PART-REPORT-T2.md`. The guarded shell and checklist remain incomplete.

- Gallery states, keyboard accessibility, plain-text labels, stagger policy and queued store refresh added; see `PART-REPORT-T2.md` for limits.

- Notification helper and startup bounds, theme request serialization and
  visualizer hide/show handling added; fake-I/O harnesses are UNTESTED-LIVE and
  skipped here. See `PART-REPORT-T2.md` for checks and remaining scope.

- Added minimal user-initiated preview controls, quality-gated surface shadow,
  and explicit notification bus owner count. Tests and live limitations are
  recorded in `PART-REPORT-T2.md`; other checklist items remain incomplete.

- Added preview brightness/Bluetooth controls and bounded brightness requests;
  fake-QML and live verification limits are recorded in `PART-REPORT-T2.md`.

- Added temporary gallery quality controls, bounded gallery helpers and
  demand-gated keyboard/night-light preview controls with deferred keyboard
  completion; remaining checklist items are still open. See `PART-REPORT-T2.md`.

- Todo confirmation and calendar focus/accessibility improved; see the Part 2
  report for verification and remaining work. Part 3 has not yet been started.

- Added live notification card actions and local image presentation in the
  sidebar, with tracked-object validation; source pins and untested-live checks
  are in `PART-REPORT-T2.md`. Other unchecked work remains.

- Added per-surface entrance transitions with quality/reduced-motion fallback;
  offscreen execution remains skipped here, and exit animations are not provided.

- Serialized overlapping stats/network requests and prevented duplicate
  visualizer startup; see report for tests and UNTESTED-LIVE checks.

- Installer now safely installs bundled licensed fonts without enabling the
  experimental shell; manifest/cache and live verification are in the report.

- Isolated preview now has registry-gated bar navigation and a calendar; QML
  runtime and compositor interaction remain UNTESTED-LIVE. Session guard stays.

- Preview overview now shows compositor windows and validates workspace requests;
  themed panel backing is wired. These features remain UNTESTED-LIVE.

- Handoff now checks explicit IPC readiness and validates standalone startup's
  selected pack before stopping Classic; fake fault-injection coverage passes.
  Live window readiness remains unverified and the production guard is retained.

- Added quality-specific Cava rates, spectrum smoothing, motion examples, and
  informational backing-window readiness probes. No tests run in this batch;
  production guard and unchecked tasks remain unchanged (UNTESTED-LIVE).

- Wired visibility-gated input and idle services to explicit sidebar controls,
  with confirmation for disabling a device; added static reduced-motion
  visualizer fallback. No tests run; UNTESTED-LIVE and unchecked tasks remain.

- Added sidebar service-error feedback, informational doctor window status,
  gallery hover/press examples and reduced-idle spectrum smoothing. No tests run;
  UNTESTED-LIVE, with the open tasks and startup guard unchanged.

- Added confirmed pointer-acceleration requests, visible transfer rates and
  on-demand keyboard focus for bar controls. No tests run; UNTESTED-LIVE.

- Tightened clock/network demand gating, added task removal, and refreshed the
  notification ownership observation on sidebar open. No tests run;
  UNTESTED-LIVE. Open checklist tasks remain open.

- Improved re-enabled bar state and serialized timed-out theme projections;
  added multiple-player selection and themed spectrum spacing. No tests run;
  UNTESTED-LIVE, remaining checklist items unchanged.

- Added a visible-backing-window prerequisite around Dynamic handoff and
  serialized cancelled network/stats samples. No tests run; UNTESTED-LIVE.
  The session guard and open checklist items remain.

- Added a safe edge fallback for center-positioned bars, keyboard-accessible
  workspace controls and gallery hover/tooltip improvements. No tests run;
  UNTESTED-LIVE.

- Grouped live notification cards and hardened brightness cancellation against
  stale process results. No tests run; UNTESTED-LIVE, guard unchanged.

- Added fixed-namespace compositor glass rules with an opaque quality fallback;
  live rendering and actual GPU cost are UNTESTED-LIVE. No tests run.

- Aligned Dynamic entry-point preflight with XDG config discovery. No tests run;
  session behavior remains UNTESTED-LIVE.

- Bounded sound requests and serialized cancelled workers. No tests run;
  playback remains UNTESTED-LIVE.

- Connected per-component shape tiers to shared controls and surfaces while
  retaining explicit round/pill variants. No tests run; UNTESTED-LIVE.

- Implemented optional, schema-validated pack spectrum geometry with legacy
  defaults and a bounded renderer. No tests run; UNTESTED-LIVE.

- Serialized timed-out local-store, input and night-light workers before
  refreshing their state. No tests run; UNTESTED-LIVE.

- Updated the report's task summary to reflect the current implementation and
  distinguish historical verification from subsequent untested changes.

- Corrected lazy-loader cancellation so hiding during incubation explicitly
  cancels loading before deactivation. Source-reviewed; no tests run and
  compositor behavior remains UNTESTED-LIVE.

- Added explicit theme/surface IPC error reporting while retaining the prior
  accepted theme on failure. No tests run; UNTESTED-LIVE.

- Bound each panel's visibility to its registry state as a second defense
  against stale lazy windows. No tests run; UNTESTED-LIVE.

- Added bounded custom timer input and explicit confirmed recovery controls for
  the three local stores. No tests run; UNTESTED-LIVE. Task 9 is now explicitly
  open because historical checks predate subsequent changes.

- Added bounded NetworkManager connection-state reporting separately from Wi-Fi
  and throughput data. No tests run; UNTESTED-LIVE.

- Added independent network-counter availability, low-quality icon fallbacks,
  and calendar weekday labels. No tests run; UNTESTED-LIVE.

- Tasks 2, 4 and 7 are marked implemented on a code-only basis; live behavior,
  measurements and tests remain unverified as requested. Tasks 1, 3 and 9 and
  acceptance remain open. This is not a production-readiness claim.

- Expanded gallery state examples and added a reduced-motion-aware
  indeterminate progress indicator. No tests run; UNTESTED-LIVE.

- Added an interactive gallery state matrix and local examples for task and
  notification actions. Task 3 is marked implemented in code; actual visual and
  accessibility behavior remains UNTESTED-LIVE, with no tests run.

- Tightened the readiness probe to the startup bar and exposed startup theme
  errors through doctor. No tests run; UNTESTED-LIVE and the guard remains.
