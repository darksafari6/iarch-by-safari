# Part 2 progress — shell core, services, components, theme runtime

Rewritten 2026-12-05 for the pass that made the shell **run in a real QML engine**
here. The previous version of this file had 40+ appended bullet lines, two tasks
unticked, and a report that opened with "INCOMPLETE"; between them a reader could
not tell that the code was mostly built, or that none of it had ever executed.
Both statements are now settled by running it.

Legend: **[x]** is built, tested and committed. **UNTESTED-LIVE** means it needs a
compositor, a GPU or a real session and is recorded in `docs/UNVERIFIED.md`.

- [x] **Task 1 — shell skeleton, IPC, lazy surfaces, launcher, opt-in autostart.**
      `iarch/shell/shell.qml` (guarded) → `ShellCore.qml` creates 46 service
      objects, `ThemeRuntime`, `SurfaceRegistry` and `SurfaceHost`; three
      `IpcHandler` targets — `iarch.theme` (apply/applyImmediate/status/commit/
      hello/ping/current/sessionReady/reload/lastError), `iarch.surface`
      (toggle/open/close/status/mapped/lastError) and `iarch.sound` (play).
      Six `LazyLoader`s, one per surface, activated async on demand and cancelled
      on hide. `scripts/iarch-shell.sh` drives start/gallery/preview/quality/perf;
      `shell_autostart.py` writes an opt-in systemd user unit without enabling it.
      **The engine cannot start**: `SurfaceWindow` sets `WlrLayershell.*`, an
      attached object no pure-QML double can supply, so `ShellCore` does not
      construct offscreen. `tests/test_shell_qml_engine.py` asserts that precise
      limit rather than hiding it.
- [x] **Task 2 — services, one file each, demand-gated.**
      46 QML files under `iarch/shell/services/` covering every service the
      plan names (Audio, Media, Network, Bluetooth, Battery, Brightness,
      Notifications, Compositor, Clock, Todo, Timer, Stopwatch, Stats, Visualizer,
      Sounds, Keyboard, Idle, Screenshot, Recorder, NightLight, InputToggles) plus
      the bar, launcher, overview and sidebar views. Each exposes `available`,
      `error` and live values, uses argument lists, and reports a missing tool as
      unavailable. Polling is gated on a visible consumer: every `active:` binding
      in `ShellCore.qml` is a `shell.shown()` or `shell.barNeeds()` call, asserted
      by regex so a new service cannot start just by existing. **UNTESTED-LIVE**:
      no PipeWire, MPRIS, UPower, BlueZ, NetworkManager, cava or Hyprland here.
- [x] **Task 3 — pure QtQuick component library and gallery.**
      32 components and 11 motion helpers in `components/`, every type the plan
      names plus `WorkspaceIndicator` and `ThemeTransition`. No file imports
      Quickshell. **56 instances across the states that change a code path build in
      a real QML engine** (`tests/qml/ComponentGallery.qml`, run by
      `tests/test_shell_qml_engine.py`), and `pyside6-qmllint` is warning-free over
      all 46 files. The gallery covers every shipped component, asserted against
      the directory listing so a new component cannot be added without an entry.
- [x] **Task 4 — theme runtime, validated and hot-swapping.**
      `runtime/Theme.qml` (single source of palette, shape, type and motion
      tokens), `ThemeRuntime.qml` (accepts a two-part bundle, cross-fades colours
      over 300 ms, requests the pack's transition), `SurfaceRegistry.qml` and
      three JS modules that validate a projection before any token changes. **Run
      in a real engine**: a bundle produced by `iarch/cli/shell_projection.py` is
      applied, a bundle with an unknown key or an invented colour is refused and
      the previous theme stays, `--no-transition` suppresses exactly the transition
      signal, and reduce-motion wins over the pack. Zero colour literals outside
      `Theme.qml`, enforced by `tools/lint_no_hex_qml.py`.
- [x] **Task 5 — motion library and reduced-motion fallbacks.**
      All twelve helpers the plan names exist, including `ChamferReveal`, which the
      audit listed as the one gap. Each reads its duration and easing from
      `Theme.motion`, and each falls back to no animation under reduce-motion or
      low quality. Documented in `docs/SHELL-MOTION.md`; all eleven helpers build
      in the real engine. Live rendering UNTESTED-LIVE.
- [x] **Task 6 — fonts and icons.**
      Four OFL variable faces vendored with their licences beside them (Inter,
      Outfit, JetBrains Mono, Nunito), eight Lucide shell icons with the upstream
      licence, `FontLoader` in `Theme.qml` with an installed-family preference and a
      system fallback, and `shell_fonts_install.py` wired into the installer.
      Actual glyph rendering UNTESTED-LIVE.
- [x] **Task 7 — quality, performance, battery.**
      Four quality levels drive blur, shadows, shaders, spectrum frame rate,
      animation scale and cava configuration; game mode and low battery lower the
      effective level without rewriting the preference. `iarch-shell perf` samples
      a running shell and refuses to invent numbers when there is none; the new
      `--library` mode measures what *can* be measured offline: **56 instances in
      ~61 ms, 77 MB peak resident** against a 400 ms / 120 MB library budget. The
      3 percent idle-CPU and 250 MB session limits remain UNTESTED-LIVE and the
      report says so.
- [x] **Task 8 — doctor and documentation.**
      `iarch-doctor shell` reports both engines, the notification owner, cava,
      wf-recorder, grim, brightnessctl, the four bundled fonts, pack validation, IPC
      reachability and window mapping. `docs/SHELL-SERVICES.md`,
      `docs/COMPONENTS.md` and `docs/SHELL-MOTION.md`. Live probes UNTESTED-LIVE.
- [x] **Task 9 — tests and gates.**
      **Every shell harness in `tests/qml/` now executes** instead of being read as
      text, and the suite grew a real-engine module. Service parsers, the three
      local stores, token loading and fallback, IPC argument validation, the colour
      lint and the gallery load are all covered. `tools/qml_engine_env.sh` installs the
      engine the offscreen tests need into a throwaway prefix, and CI installs the
      wheel plus four system packages so those tests run there rather than skipping.
      Full suite: **2,605 tests, OK, 7 skipped**.
- [x] **Acceptance review and report.** `docs/PART-REPORT-T2.md` rewritten.

## What this pass changed, and why it is the important part

Seven defects were found by *running* the shell that reading it could not find:

| Defect | Why text tests missed it |
| --- | --- |
| `implicitWidth` assigned on a `Text` used as a `Dialog` contentItem (two files) | the property name is valid; only Qt knows it is read-only |
| `TodoHarness.qml` called `toggle()`/`clicked()` on the list delegate | the harness had never run, and nothing else referenced those names |
| A real projection bundle was refused because `order: []` arrives as a non-array QJSValue | `Array.isArray` fails only for a value that crossed from a helper process |
| `Icon.qml` read outer ids from inside a `Component`; three qmllint warnings | neither is a syntax error, and the gallery had never loaded them |
| The lint gate passed `-W 0`, removed in Qt 6.5, so it failed with a real linter and skipped without one | both look like "not a problem" in a summary line; the option had never been exercised against a real tool |
| `tests/test_shell_qml_adapters.py` probed with `python3` and a backend variable Qt 6.5 rejects, so all eight tests always skipped | the skip message blamed a missing PySide6, which was present in a prefix |
| `CompletionHarness.qml` required a probe call the adapter correctly refuses while one is in flight | the harness had never run, and the refusal is the behaviour under test |

## Not claimed by this part

No surface of Parts 3 and 4 exists (`surfaces/` is seven READMEs). No theme pack of
Part 5 exists. There is no sound generator (Part 6, `D-T1-12`). There is no
Settings Themes page (Part 7). **M1 is still not met**: the guard stays until a live
session proves `sessionReady`, and nothing in this part rendered a frame.
