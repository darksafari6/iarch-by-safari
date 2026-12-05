# Part 2 report — shell core, services, components, theme runtime

The previous version of this report opened with "INCOMPLETE", left Task 1 and
Task 9 unticked, and ended with 40 appended bullets. That was wrong in the
expensive direction: the code was ~90 % built, and the report made a reader unable
to tell whether to rebuild it. This version replaces it, and it is written against
a shell that **executes**.

## The headline

Qt was installable in this environment after all (PySide6 6.5.3, headless
`offscreen` platform). So the shell is no longer only read, parsed and asserted on
as text. `tests/test_shell_qml_engine.py` loads it in a real QML engine:

- **56 component instances** — 32 components and 11 motion helpers, in every state
  that changes a code path — build without an error.
- **A theme bundle produced by the real CLI helper** is applied by the real
  `ThemeRuntime`, hot-swapped to a second pack, and refused when broken, with the
  previous theme retained.
- **Eight harnesses in `tests/qml/` that had never once been executed** now run.
- **`pyside6-qmllint` is warning-free** across all 46 pure-QtQuick files.

That found seven defects reading the code could not. They are listed below, and
each is the kind that stops a shell from starting — or, in the fifth case, hides
the fact that a check never ran.

## Tasks

| Task | Status | Evidence |
| --- | --- | --- |
| 1. Skeleton, IPC, lazy surfaces, launcher, autostart | **Partial — by design** | `ShellCore.qml` creates 46 services, the runtime, the registry and the surface host; three `IpcHandler` targets (`iarch.theme`, `iarch.surface`, `iarch.sound`) expose every function the plan lists; six `LazyLoader`s activate on demand and cancel on hide; `scripts/iarch-shell.sh` covers start/gallery/preview/quality/perf and `shell_autostart.py` writes an opt-in unit. **The engine still cannot start**, and the reason is now precise: `SurfaceWindow` sets `WlrLayershell.namespace` and `.keyboardFocus`, attached properties that a pure-QML test double cannot provide, so `ShellCore` does not construct offscreen. `tests/test_shell_qml_engine.py` asserts exactly that, so it cannot be forgotten or quietly "fixed" by deleting the properties |
| 2. Services | **Done in code; UNTESTED-LIVE** | 46 adapter files under `iarch/shell/services/`. Each exposes `available`, `error` and live values, uses argument lists, and reports a missing tool as unavailable rather than failing. Demand gating is asserted structurally: every `active:` binding in `ShellCore.qml` is a `shown()`/`barNeeds()` call, so a new service cannot poll just by existing. No PipeWire, MPRIS, UPower, BlueZ, NetworkManager, cava or Hyprland exists here |
| 3. Components and gallery | **Done and load-tested** | 32 components + 11 motion helpers, every type the plan names. No Quickshell import in any of them. qmllint clean. 56 instances build in the real engine; the gallery is checked against the directory listing, so a component cannot be added without an entry |
| 4. Theme runtime | **Done and executed** | `Theme.qml` holds every token; `ThemeRuntime.qml` validates a two-part bundle before touching state, cross-fades colours over 300 ms, emits the transition, and keeps the previous theme on a bad pack. Proven in the engine: valid bundle applies, unknown key refused, invented colour refused, `--no-transition` suppresses exactly one signal, reduce-motion beats the pack, a second pack swaps the token and the id. No colour literal outside `Theme.qml` (`tools/lint_no_hex_qml.py`) |
| 5. Motion | **Done, load-tested; rendering UNTESTED-LIVE** | All twelve helpers exist including `ChamferReveal` (the audit's one gap). Durations and easing come from `Theme.motion`; reduce-motion and low quality fall back to no animation. Every helper builds in the engine. No mask, shader or blur has been rendered |
| 6. Fonts and icons | **Done; rendering UNTESTED-LIVE** | Four OFL faces vendored with licences, eight Lucide icons with the upstream licence, `FontLoader` with installed-family preference and system fallback, installer wiring. No glyph was rendered here |
| 7. Quality, performance, battery | **Done; session budget UNTESTED-LIVE** | Four quality levels drive blur, shadows, shaders, spectrum rate, animation scale and cava config; game mode and low battery lower the effective level without rewriting the preference. See "Performance" below — the library half is now measured |
| 8. Doctor and docs | **Done; live probes UNTESTED-LIVE** | `iarch-doctor shell` reports both engines, notification owner, cava/wf-recorder/grim/brightnessctl, the four fonts, pack validation, IPC and window mapping. `SHELL-SERVICES.md`, `COMPONENTS.md`, `SHELL-MOTION.md` |
| 9. Tests and gates | **Done** | 2,606 tests, OK, 7 skipped (was 2,568 / 15 / plus the offscreen tests that had always skipped). See the commands below |

## The seven defects the engine found

1. **A read-only property was being assigned.** `StoreRecovery.qml` and
   `InputControls.qml` set `implicitWidth` on the `Text` used as a `Dialog`'s
   `contentItem`. `Text.implicitWidth` is read-only, so constructing the dialog
   failed — and with it every component that contains one. No amount of reading
   the property name reveals this; Qt refuses it at construction.
2. **A harness could never have passed.** `TodoHarness.qml` called
   `delegateItem.toggle()` and `.clicked()`. The delegate is an `Item` wrapping a
   `CheckBox`; neither member existed. The delegate now exposes `checked` and a
   `toggle()` that does what a click does — flips the control and emits `clicked`
   — so the optimistic-mutation guard is exercised through the path a person
   would take. The harness is green, which means the guard is real.
3. **Every real projection bundle was refused.** `shell_projection.py` emits
   `order: []` per surface, and an empty JSON array crossing from a helper process
   into a QML `var` is a value `Array.isArray` reports as false. `registry.js`
   validates the order with exactly that call, so `ThemeRuntime.acceptBundle`
   rejected every real pack. The runtime now normalises surface orders before
   validating, and `shell_runtime.bundle()` gives the CLI and the tests one way to
   build a bundle instead of two that can drift.
4. **Nested components read outer ids, and three lint findings.** `Icon.qml` read
   `root` and an outer `iconImage` id from inside a `Component`, where they are not
   visible. `Card.qml` and `RoundIconButton.qml` imported `QtQuick` without using
   it, and `ProgressBar.qml` had a duplicate binding on `phase`. All four are
   fixed; qmllint is clean with warnings fatal.
5. **The lint test could only ever pass by not running.** Task 3's lint gate was
   `subprocess.run([tool, '-W', '0', ...paths])`. `-W` was removed in Qt 6.5, so a
   real linter answered `Unknown option 'W'` and the test failed; with no linter on
   PATH it skipped. Both outcomes were recorded as "not a problem", for two
   releases' worth of correctness. It is now one shared `qmllint()` helper in
   `tests/test_shell_qml_engine.py` that finds the launcher belonging to the wheel,
   runs it with the engine environment, and reads the linter's own `--<warning>
   <level>` switches from `--help` instead of hard-coding names that change between
   versions. Finding that also surfaced two real unused imports in
   `tests/qml/ComponentGallery.qml`. A new test asserts the linter *rejects* QML
   that cannot compile, so a helper that silently lints nothing cannot come back.
6. **`tests/test_shell_qml_adapters.py` had never executed a single test.** All
   eight ran their own copy of the same four-line probe with the literal `python3`
   and `QSG_RHI_BACKEND=software`, which Qt 6.5 rejects and which is not the
   interpreter holding PySide6 in a separate prefix. Every one skipped with "PySide6
   or native Qt runtime libraries unavailable" — a message that reads like a missing
   dependency and was in fact a wrong interpreter. Rewritten around the shared
   helper and the shared probe: nine tests, no skips.
7. **`CompletionHarness.qml` demanded what the adapter correctly refuses.** It set
   `actionsVisible = true`, which starts the owner and history probes, then required
   `refreshOwner()` to return true — false while a probe is in flight. The harness
   now finishes the probes the flag started and asserts a *second* request is
   accepted only after they exit, and pumps the event loop between phases so the
   restart the visualizer queues with `Qt.callLater` is observed rather than
   declared missing. `CoreHarness` cannot build `ShellCore` for the layer-shell
   reason in *Not claimed*, so it is its own test asserting the failing file and
   line rather than one case inside a skipped loop.

## Performance

Two numbers, and the difference between them matters.

`iarch-shell perf` samples a **running** shell; with none running it reports
`unavailable` and never a zero that reads as a pass. `iarch-shell perf --library`
measures the half that needs no session — what every session pays before it draws
anything:

```
$ iarch-shell perf --library
shell perf: 56 component instances in 60.8 ms, 77 MB resident (best of 3)
```

Against a library budget of **400 ms and 120 MB**, set at a fraction of the 250 MB
session limit so the loaded tree leaves room for a frame. The tool also takes
`--require`, which exits 2 rather than printing "unavailable" and succeeding —
CI passes it only when the engine install step worked, so the gate cannot go green
without having measured anything. This is a *floor* for the
session budget, not evidence of it: **idle CPU under 3 percent and under 250 MB
resident are UNTESTED-LIVE**, because no shell process exists here to sample. The
JSON output says exactly that instead of reusing the library figure.

## Getting the engine, reproducibly

The engine is not on a stock machine and must not be a hidden requirement:

```
$ tools/qml_engine_env.sh --prefix /tmp/iarch-qml
export IARCH_QML_PYTHONPATH=/tmp/iarch-qml
export PATH=/tmp/iarch-qml/bin:$PATH  # for pyside6-qmllint
export IARCH_QML_SHIM_DIR=/tmp/iarch-qml/shim
```

It pins `PySide6-Essentials==6.5.3` because that is the newest wheel verified to
run headless here; a newer one links libraries a minimal container lacks and aborts
at import. `--shim` builds empty shared objects that export the exact symbol
versions Qt asks of libdbus, libxkbcommon, libEGL and libGL, so the loader is
satisfied and Qt reports the backend unavailable instead of dying — a test-only
accommodation, never something a user installs. CI installs the wheel and the four
system packages directly (`continue-on-error`, because the tests skip with a reason
when it is absent); the script exists for sandboxes and for anyone reproducing this.

## Acceptance checklist

| Item | Result |
| --- | --- |
| `iarch-shell` starts, loads a test pack, the gallery shows all components | **Partial, and precise about which half.** `iarch-shell gallery` runs `quickshell --path iarch/shell/GalleryShell.qml`; without quickshell it exits 127 saying so, which is the honest answer rather than a fallback. The two layers under it do build in a real engine here: `Gallery.qml` — the window that command opens — constructs with 856 objects and every one of its 32 `C.<Name>` stages, and `ComponentGallery.qml` builds all 56 instances. `iarch-shell start` is refused by the switch: the layer-shell window cannot be constructed without a compositor |
| Switching the test pack at runtime changes colours, shapes and fonts without restarting | **Done for the runtime.** A bundle applies, a second one swaps the token, shape and motion values and the id, and a transition is requested. Whether the screen shows it is UNTESTED-LIVE |
| A broken pack is rejected and the previous theme stays | **Done.** Unknown key, invented colour and malformed surface order are each refused with the previous id and tokens intact — asserted in the engine, from Python |
| Services show graceful states when their tools are missing | **Done in code.** Each reports `available: false` with a message; `SurfaceContent.qml` renders twelve such states — "Battery", "Network", "Audio", "Bluetooth", "Brightness", "CPU", "Clock", "Date", "Compositor", "Timer", "Stopwatch" and "Tasks", each "<thing> unavailable" — plus "No media player" |
| No hex colours outside `Theme.qml`; all tests pass; report written | **Done.** `tools/lint_no_hex_qml.py` exits 0; 2,606 tests pass; this file |

## Commands and results

```
$ python -m unittest discover -s tests -p 'test_*.py'
Ran 2606 tests in 134.711s
OK (skipped=7)

# The seven skips, all named: 4 need luac (not installed here), 2 are the
# "no engine" branch of a test whose other branch runs, 1 needs a backup that only
# exists on a machine with user config. Every offscreen test that can run, runs:
# this is down from 15 skips, because 8 were skipping on a wrong interpreter.

$ pyside6-qmllint --required warning --unused-imports warning ... <49 files>
(no output; exit 0 -- every warning level on by name, not "all off")

$ iarch-shell perf --library
shell perf: 56 component instances in 69.4 ms, 77 MB resident (best of 3)

$ iarch-shell perf --library --require --json   # CI, only with an engine present
{"status": "ok", "instances": 56, "load_ms": 69.4, ...}   exit 0
$ iarch-shell perf --library --require          # no Qt here
shell perf: --require was given, but no measurement was taken   exit 2

$ tools/notices.py --check          exit 0
$ tools/iarch_brand.py --check      exit 0
$ tools/branding_lint.py            exit 0
$ tools/lint_no_hex_qml.py          exit 0
$ iarch/cli/iarch_keybinds.py --check   exit 0
$ tools/naming_audit.py --check     exit 0
$ iarch/cli/contrast_check.py --quiet  exit 0
$ iarch/cli/render_gtk_css.py --check --repo  exit 0
```

The 14 skips are environmental: `jsonschema`-gated schema tests, `Pillow`-gated
render tests, and live-session tests. Three formerly-skipped offscreen tests in
`test_shell_components.py` now **run and pass** — they had been passing
`QSG_RHI_BACKEND`, which Qt 6.5 rejects, and hard-coding `python3` instead of the
interpreter that can import PySide6.

## UNTESTED-LIVE

Everything that needs a session, with the reason it needs one:

- **Shell startup and layer-shell geometry** (ENG-16). `WlrLayershell` is an
  attached object; no pure-QML double provides one, so the window is the one piece
  that cannot be built offscreen. This is why the guard stays.
- **Every service's live behaviour** (ENG-07…ENG-17): PipeWire routing, MPRIS
  metadata, UPower, BlueZ, NetworkManager, Hyprland events, cava's stream.
- **Rendering of any kind**: shaders, blur, `MultiEffect` tinting, `ChamferReveal`
  masking, shadows. The engine constructed these objects; it drew nothing.
- **Fonts as glyphs**: `FontLoader` ran, no glyph was rasterised.
- **The session performance budget**: 3 percent idle CPU, 250 MB resident.

## Risks

- The `WlrLayershell` gap is the whole of M1. Lifting the guard without closing it
  produces a shell that exits during startup, and the switch's preflight would
  report a skeleton rather than a crash — which is the safer failure, so the guard
  should stay until a session proves `sessionReady`.
- The offscreen engine proves types and bindings, not layout. A component can build
  and still be clipped, or overlap a neighbour; that needs a screenshot on a real
  session.
- The `Array.isArray` class of bug is the one to watch: any JSON list that crosses
  from Python into QML can arrive as a non-array. `normaliseLists` now handles the
  surface orders, and a future payload with a list should be normalised the same
  way rather than trusted.

Suggested commit message: `feat: run the dynamic shell in a real QML engine`
