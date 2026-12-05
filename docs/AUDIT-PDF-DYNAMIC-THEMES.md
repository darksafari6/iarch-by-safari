# Deep audit — iArch-Dynamic-Themes-AI-Prompt-NonStop.pdf against this repository

Audited: 34-page PDF (produced 2026-11-27, ReportLab) against the tree at `cd5d3b0`.
Method: every file, command, keybinding, package and hex value the PDF names was checked against the
repository with a command; every quoted contrast ratio was computed with the WCAG 2.1 formula. The six
reference screenshots embedded in the PDF were extracted and measured. Nothing below is inferred from
the PDF's own prose.

**The PDF is a build plan, not an audit, and it is not a description of the current repo.** It contains
7 parts, 41 named tasks, ~30 acceptance checkboxes, ~45 named artifacts and 10 keybindings. Of those,
this repository has already built a substantial and in some places fuller version: the hard part (Part 1's
transactions, ownership handover and guarded switch) is largely done and fake-tested, while several
"done" claims in the repo are stale and several PDF instructions are now **wrong for this codebase** and
must not be followed literally.

Read this file before running any part of the PDF.

---

## 0. Verdict in one table

| PDF part | Tasks | Built in repo | Partly built | Not built | Repo's own claim | Honest state |
| --- | --- | --- | --- | --- | --- | --- |
| T1 Strategy, pack format, layout, CLI, state, policy, milestones | 8 | 7 | 1 | 0 | Done (guarded, UNTESTED-LIVE) | **Substantially correct**; 6 stale sub-claims (§3) |
| T2 Shell core, services, components, runtime, motion, fonts, quality, doctor | 9 | 8 | 1 | 0 | T2 report says INCOMPLETE, Task 1 and 9 unticked | **Contradicts itself**: components/services/runtime exist and work in tests; report says otherwise |
| T3 Bars, overview, launcher, dock, OSD, lock, session, layer rules | 9 | 2 | 2 | 5 | Report says INCOMPLETE | **Correct** — 5 of 9 not started; §4 |
| T4 Sidebars, notifications, assistant, timer, OSK, small tools | 6 | 0 | 0 | 6 | No report exists | **Not started**; §5 |
| T5 Six theme packs, wallpapers, parity checklists | 5 | 0 | 0 | 5 | Planned, reference pack only | **Not started**; §6 |
| T6 Per-theme Hyprland/GTK/Qt/terminal/fonts/cursor + synthesized sounds | 6 | 2 | 1 | 3 | Sounds "scheduled at M4" | **Partly built** (app theming host exists, no sound system); §7 |
| T7 Settings page, installer, shortcuts, QA, CI, release | 7 | 2 | 2 | 3 | No report exists | **Not started**; §8 |

Two "done" documents overclaim (T1 report, milestone table), two underclaim (T2 report vs its own
progress file, README vs ROADMAP), and three parts (T3 remainder, T4, T5) are genuinely unstarted while
one (T6) has a functioning host that only needs per-theme data and a sound generator.

---

## 1. Where the PDF is factually wrong about this repo — do not follow these literally

Each of these would produce a broken or contradictory change if pasted in as written.

| # | PDF says (task) | Reality | If followed literally |
| --- | --- | --- | --- |
| 1 | **T4/T7:** `Super+I` = right sidebar, `Super+N` = notification centre, `Super+Ctrl+Z` = timer panel, `Super+Ctrl+T` = theme cycle, `Super+Ctrl+M` = "already mute speakers" (T4 Task 6, T7 Task 2) | All four of the first are **taken**: `Super+I` = `applications.control-center` (Control Center), `Super+N` = `notifications.clear`, `Super+Ctrl+Z` = `session.suspend`, `Super+Ctrl+T` = `appearance.theme-mode`. `Super+Ctrl+M` is **free** — speakers mute is `XF86AudioMute` | Re-binding four keys silently overrides the Control Center, the notification-clear action and **Lock-and-suspend**, and then binds "sounds mute" to a key the PDF already assumed was mute |
| 2 | **T4 Task 6:** "`Super+A` stays the audio panel" | `Super+A` = `screenshots.annotate-screenshot` (Annotate screenshot) | Wrong premise for the whole free-cell analysis |
| 3 | **T4/T7:** "`Super+N` notification centre" and "notification center (Super+N)" | `Super+N` clears notifications; there is no centre surface | A key that dismisses instead of opening |
| 4 | **T1 Task 4 / T6 Task 1:** dynamic apply writes `~/.config/iarch/hypr/theme.conf`, sourced through a "managed block" | `~/.config/iarch/hypr` does not exist. Hyprland is Lua (`require("generated/theme.lua")`); per-theme decoration is already emitted as **Lua** by `session_theme.render_hypr_theme` (`rounding`, `blur.*`, …). A `theme.conf` has no consumer | A dead file plus a regression of namespaces from `ishell-*` back to `noctalia-*` (see #5) |
| 5 | **T3 Task 8, T6 Task 1:** layer rules for namespaces `ishell-*` | The shell already uses `ishell-<surface>` (`SurfaceWindow.qml:29`), and `glass.lua` styles `^noctalia-*$`. Nothing in `glass.lua` or the theme renderer emits `ishell-` rules — the two engines' surfaces are styled asymmetrically | Classic keeps blur, Dynamic gets none, until layer rules are generated per engine (a real gap, §4) |
| 6 | **T3 Task 2:** overview on `Super+Tab` | `Super+Tab` is **free** and Hyprland's own window cycling is `Alt+Tab` here. Feasible — but `Super+Tab` is the only overview key in the PDF that is actually available | Fine, but the PDF assumes others are free when they are not |
| 7 | **T7 Task 3:** `install.sh --themes all --engine dynamic --no-sounds --dry-run --full --resume` | `install.sh` has exactly three switches (`--yes`, `--preflight-only`, `--help`); `--dry-run` **does not exist** and the README says so | A documented flag set that exits 2 ("unknown argument") — by design |
| 8 | **T7 Task 3:** read `lib/packages.sh`, `docs/INSTALL.md`, `docs/RECOVERY.md` | `docs/INSTALL.md` and `docs/RECOVERY.md` **do not exist** (install notes live in `InstallNotes.md`, recovery in `docs/glass-experience.md` + `iarch-theme recover`) | An agent "following the docs" lands nowhere |
| 9 | **T7 Task 3:** Fedora parity in `docs/PLATFORMS.md` | No `docs/PLATFORMS.md`. Fedora is a separate 1 212-line installer with **no** `lib/` sourcing, no flags, no preflight, 8 raw prompt loops, a blanket `chown -R ~/.config` and a `curl \| sh` (§9) | Parity is a rewrite, not a doc update |
| 10 | **T4 Task 4:** on-screen keyboard injects through `wtype` | `wtype` uses the `zwp_virtual_keyboard_v1` protocol, which is **not implemented by Hyprland**; an unverified item would ship as a key that types nothing | A keyboard that silently does nothing on the target compositor; needs a verified injector and an `UNVERIFIED` row |
| 11 | **T5:** the six screenshots are "visual references… sample colors from them" | They contain **copyrighted anime wallpapers and album art** — e.g. a character portrait from the *Hardcore Syndrome* album art and a `REDALICE -ALIVE` cover. The PDF forbids shipping them but still asks for colour sampling | Sampling hex from art you may not ship is fine; cropping or tracing it into a "procedural" recipe is not. Recipes must be written from the mood description only |
| 12 | **T5:** the packs are `data/themes/<id>/` directories | `data/themes/` holds six **flat** Classic packs plus one directory (`dynamic-reference/`). Only directory packs are Dynamic | Easy to get wrong: a flat file is Classic by definition (`PACK_ENGINE_TO_ENGINE`, decision D-T1-03) |
| 13 | **T3 Task 1, T2 Task 3:** "a layer-shell window with namespace ishell-bar (verify the property name)" | Already implemented and correct: `WlrLayershell.namespace` (`SurfaceWindow.qml:29`), `WlrLayershell.keyboardFocus` (`:33`) | Nothing to do; don't rewrite it |
| 14 | **T2 Task 1:** `iarch-shell gallery` shows every component | The gallery exists and is reachable — `scripts/iarch-shell.sh` gallery/preview — but only when `quickshell` is installed; it is not on `PATH` as a subcommand of a session shell that cannot start | "Gallery works" ≠ "shell works": the entry point refuses by design |
| 15 | **T7 Task 7:** "bump the version once" | `VERSION` = 0.5.0 and settings-app `pyproject.toml` must agree (asserted by test). A bump is one file plus a CHANGELOG section, not "once at the end of every part" | Seven bumps for seven parts contradict the repo's one-version policy |

---

## 2. The parts whose own reports contradict the tree

This is the most expensive problem in the repository, because it makes every downstream claim unreadable.

### T2: the report says INCOMPLETE while the code is built

`docs/PART-REPORT-T2.md` opens with "This report is a work-in-progress inventory… INCOMPLETE", and
`docs/PART-PROGRESS-T2.md` leaves **Task 1** (shell skeleton) and **Task 9** (tests) unticked. Yet:

| T2 task | Evidence in tree |
| --- | --- |
| 1 shell skeleton, IPC, lazy surfaces | `ShellCore.qml` (97 lines) creates 48 singletons; `SurfaceIpc.qml` exposes `iarch.surface` toggle/open/close/status; `ThemeBridge.qml` exposes `iarch.theme` apply/commit/status/sessionReady; `SurfaceHost.qml` has six `LazyLoader`s; `shell_autostart.py` writes a systemd user unit |
| 2 services | 48 adapter files under `iarch/shell/services/` (Audio, Media, Network, Bluetooth, Battery, Brightness, Notifications, Compositor, Clock, Todo, Timer, Stopwatch, Stats, Visualizer, Sounds, Keyboard, Idle, Screenshot, Recorder, NightLight, InputToggles) |
| 3 component library | **all 30 components the PDF names exist** (verified one by one); 2 extra (`WorkspaceIndicator`, `ThemeTransition`); `Gallery.qml` 218 lines |
| 4 theme runtime | `runtime/Theme.qml`, `ThemeRuntime.qml`, `SurfaceRegistry.qml`, `registry.js`, `projection.js`, `quality.js` |
| 5 motion | 11 of 12 helpers exist; `Chamfer reveal` is the one missing (it is the only "clip animation" the angular themes need, §6) |
| 6 fonts/icons | 4 OFL font families, 11 shell icons, `FontLoader` use, `shell_fonts_install.py` |
| 7 quality/battery | `Quality.qml`, `quality.js`, `iarch_shell_perf.py` (119 lines) |
| 8 doctor/docs | `iarch-doctor shell`, `docs/SHELL-SERVICES.md` (322 lines), `docs/COMPONENTS.md`, `docs/SHELL-MOTION.md` |

So T2 is **~90 % built and ~100 % untested-live**, and the report understates it while leaving Task 1
unticked. A reader cannot tell whether to rebuild it. The one genuine block is the guard: `shell.qml` is
4 lines containing `IARCH_SHELL_SKELETON_NOT_READY`, and `shell_switch._preflight` refuses any entry
containing that marker — so the engine is deliberately unstartable.

### T1 and the milestone table: the opposite failure

`docs/PART-REPORT-T1.md` marks all eight tasks **Done**, `docs/PART-PROGRESS-T1.md` ticks all nine boxes,
and `docs/THEMES-MILESTONES.md` labels **M1 = "Engine and runtime (Part 2)"**, implying M1 was reached.
M1's own gate is *"Start the dynamic shell and load validated tokens; switching and rollback verified on a
live session."* The shell cannot start (guard), so **M1 is not met** — and the same table says "do not
promote a milestone based only on the presence of a skeleton", which is exactly what the table then does
by naming Part 2 as its scope after Part 2 shipped as a skeleton.

T1's Done marks are defensible for transactions and pack format; they are not defensible for "engine
decision", whose deliverable was a *runnable second engine*, and not for "layout", whose `surfaces/`
contains **seven README files and no QML**.

---

## 3. Part 1 — what is genuinely done, and the six stale claims inside it

Done and fake-tested (this is the strongest work in the repo):

- Engine decision and documentation: `docs/THEMES-ARCHITECTURE.md` (224 lines), decision records
  `D-T1-01…D-T1-12` in `docs/DECISIONS.md` (360 lines).
- Pack format: `data/schemas/theme-pack*.schema.json` (9 schemas), reference pack with 7 files + a
  wallpaper recipe, unknown-key rejection, archive limits.
- One-shell rule with a journalled handoff, D-Bus owner proof at every phase, `recover`, rollback:
  `shell_switch.py`, `shell_handoff.py`, `engine_state.py`, `engine_steps.py`.
- `iarch-theme` routes Classic and Dynamic through one CLI (`theme.py` → `theme_pack_cli.py`), with
  byte-level rollback, journals, `--no-transition`, `preview`, `export`, `import`, `validate`.
- Records: `~/.config/iarch/theme.json`, overrides schema, `data/design/themes.json` →
  generated `docs/themes/STATUS.md` with a drift test.

Stale claims to correct (not new work, just truth):

1. `docs/PART-REPORT-T1.md` says the **Settings → Appearance** page and a first-run welcome tour offer the
   opt-in. The pages registry has **no** `themes` page; the Dark/Dynamic opt-in lives inside
   `appearance` rows. There is no "Themes" page — that is T7 Task 1, not T1.
2. The same report describes installer integration as done; `install.sh` installs `quickshell`,
   `python-jsonschema`, `python-pillow` in `install_dynamic_shell` (line 2190) and links the config — but
   never installs **Jinja2**, without which `iarch-theme apply` exits 2 (§9, finding A1).
3. `docs/THEMES-MILESTONES.md` scope column mislabels M1 as Part 2 while Part 2 shipped a skeleton (§2).
4. `docs/PART-PROGRESS-T1.md` ticks "Task 8: tests and repository gates — 2,537 Python tests" — the
   current suite is 2,568 and **19 are failing** (from the earlier audit; unchanged on this branch).
5. `docs/THEMES-ASSETS.md` is 33 lines. T1 Task 6 asks for a policy covering wallpapers **and** sounds
   **and** fonts **and** icons **and** previews **and** third-party code adaptation. Only the wallpaper
   path is real (there are no sound assets to have a policy about).
6. `docs/THEMES.md` (202 lines) documents the six **Classic** flat packs, not the Dynamic format; a reader
   told by the PDF to read `docs/THEMES.md` for the pack format reads the wrong format.

---

## 4. Part 3 — the real gap, and the layer-rule hole

`docs/PART-REPORT-T3.md` is **honest**: 5 of 9 tasks "not done", 2 partial. What exists:

- `runtime/overview.js` — 5×2 grid packing with clipped proportional window rectangles (pure, tested).
- `runtime/workspace_state.js` — indicator state machine, three styles (pure, tested).
- `components/WorkspaceIndicator.qml` — renders the three styles, emits click/scroll/middle-click, not
  integrated with a bar (UNTESTED-LIVE).
- `lib/launcher_math.py`, `lib/launcher_search.py`, `cli/shell_launcher.py` — bounded arithmetic, offline
  unit conversion, deterministic fuzzy ranking; no desktop-entry execution, no clipboard/emoji/web, no UI.
- `services/Media.qml` + `Visualizer.qml` — the two halves of the media dock, no dock surface.

Not started: the five bar variants, the overview overlay, the OSD set, the power menu, per-surface layer
rules, the lock surface.

The structural finding: **`iarch/shell/surfaces/` is seven README files**, one per surface
(`bar/`, `overview/`, `dock/`, `osk/`, `sidebar-left/`, `sidebar-right/`). The registry
(`registry.js:3`) already names exactly those six, and `SurfaceWindow.qml` already builds a `PanelWindow`
with `WlrLayershell.namespace = ishell-<surface>` — so the plumbing is there and every surface's body is
missing. That is the correct place for T3/T4 work: fill `surfaces/<name>/`, keep `SurfaceWindow.qml` as
the only compositor-aware file.

---

## 5. Part 4 — nothing built, and three of its instructions are unsafe as written

No `docs/PANELS.md`, no sidebar/assistant/timer/OSK surfaces, no toast server, no `iarch-sounds`.

The safe-by-default instructions in T4 are good and should be kept: local pictures only, no remote image
API, no adult categories, Ollama at `127.0.0.1:11434` by default, nothing sent without pressing send,
keys in libsecret. Three items need to change before anyone builds them:

1. **OSK injection via `wtype`** — unverified on Hyprland and almost certainly wrong (§1 #10). Needs a
   verified injector plus an `UNVERIFIED` row before the key is bound.
2. **`Super+Ctrl+S` for the left sidebar** is free, but `Super+Ctrl+Z` (timer) and `Super+N` (centres) are
   not (§1 #1). The real free cells in the Super+Ctrl layer are `A`, `G`, `K`, `M`, `R`, `V`, `W`, `X`,
   `LEFT`, `RIGHT`, `UP`… — verify with `data/keybinds.default.json` before binding, not with the PDF.
3. **Notification ownership handover** already refuses to run without proof; a new toast server inside
   the Dynamic shell must reuse `shell_handoff`, not start a second `org.freedesktop.Notifications` owner.
   The PDF says "only one server may run" but does not say the mechanism already exists.

---

## 6. Part 5 — the six themes: the invented hex values fail the repo's own gate

The PDF gives starting palettes. I computed WCAG 2.1 contrast for each (`4.5:1` text, `3:1` non-text):

| Theme | text/bg | text/surface | text/surface-high | accent/bg | accent-2/bg | verdict |
| --- | --- | --- | --- | --- | --- | --- |
| Ember | 13.37 | 12.14 | 9.76 | 7.98 | 6.13 | pass |
| Gold Noir | 16.41 | 15.50 | 12.44 | 9.13 | 12.57 | pass |
| Violet Dusk | 14.44 | 13.84 | 10.35 | 9.51 | **4.00** | pass (accent-2 is 4.00 vs 4.5 for text, ok for non-text) |
| Forest Mist | 14.87 | 13.76 | 10.98 | 13.51 | **2.48** | **fail** accent-2 `#51574C` on bg |
| Mauve Eclipse | 16.17 | 14.99 | 11.20 | 11.93 | **2.33** | **fail** accent-2 `#55495A` on bg |
| Crimson Flow | 15.20 | 13.66 | 11.61 | 7.74 | 8.54 | pass |

Every theme passes for text; two fail for their **secondary accent used as a non-text UI colour** (borders,
rings, active outlines) — exactly what `iarch/cli/contrast_check.py` gates at 3:1. If the six packs are
written with the PDF's numbers verbatim, `iarch-theme apply` will refuse Forest Mist and Mauve Eclipse at
the contrast gate, and `contrast_check.py --quiet` in CI will fail. The fix is to lighten those two
secondaries (e.g. `#6B735F`, `#6E6274`) or to declare accent-2 a decorative-only role and exclude it.

Also, the PDF's premise "sample colors from them" is not possible to satisfy honestly: the screenshots'
own palettes are **not** the hex values given (§1 #11). Measured from the extracted images, Ember's
brightest cluster is `#EEAD4F` (the PDF says accent `#F0A24A` — close), but Gold Noir's is `#C49B77`
(PDF `#D2A768`), Violet Dusk's is `#3A3D38` (PDF lilac `#CBB1F2`), Forest Mist's `#463F4F`
(PDF mint `#B5EBA0`) and Crimson Flow's `#3B2C29` (PDF coral `#F28B82`). **The PDF's palettes are a
prose description of the moods, not measurements of the screenshots.** Treat them as authored starting
values, say so in the pack `credits`, and do not claim they were sampled.

Two further T5 gaps:

- **Wallpapers**: `iarch/cli/gen_wallpapers.py` (688 lines) already generates seeded 4K WebP for the
  **Classic** presets (6 files, <600 KB). T5 asks for six new recipes at **<800 KB**, <20 s each. The
  generator exists; the six recipes do not. One new schema, six recipes, six `--check` assertions.
- **Parity checklists**: `docs/themes/` holds only `README.md` + generated `STATUS.md`. The 25-item
  checklists per theme do not exist, so no theme can honestly be marked `done`.
- `docs/PART-REPORT-T5.md` does not exist, and `docs/PART-REPORT-T4.md` does not exist. Two parts have no
  record at all, while T1–T3 have reports. That asymmetry is itself a finding: the PDF's "stop exactly
  once, after the report" rule was followed for three parts and abandoned for two.

---

## 7. Part 6 — the app-theming host exists; the sound system does not exist

| T6 task | State |
| --- | --- |
| 1 Hyprland per theme | **Mostly built, wrong output format per the PDF** — `session_theme.render_hypr_theme` emits `rounding`, `blur.{enabled,size,passes,noise,contrast}`, opacity, and is loaded by `hyprland.lua` as Lua. Gaps: no per-class opacity, no inactive dim, no gradient border, no per-theme animation curves (motion is global), **no `ishell-*` layer rules** |
| 2 App theming | **Built for GTK 3/4, Kvantum (via qt6ct), Kitty, Starship, cursor.** Gaps: **foot** (0 mentions), **fastfetch per theme** (0 mentions), **GtkSourceView scheme** (0 mentions), fish prompt untouched |
| 3 Sound system | **Not built.** No `gen_sounds.py`, no `iarch_sounds.py`, no `assets/sounds/<theme>/`, no `.ogg` or `.wav` outside the HRIR filters. `docs/DECISIONS.md` D-T1-12 explains why: a stub CLI "reads as shipped" |
| 4 Switch pipeline | **Built and journalled** — validate → restore point → render → IPC handshake → compositor reload → `configerrors` diff → rollback; `--dry-run` exists. Sound and "restart to apply" reporting are the two missing pieces |
| 5 Extras | Not built (dock gating, greeter per theme, focus glow) |
| 6 Tests/docs | No `docs/SOUNDS.md`, no `docs/THEME-INTEGRATION.md`, no determinism test (nothing to test yet) |

The sound generator is the single largest *missing subsystem* in the plan: 24 events × 6 themes = 144
synthesised files, a rate limiter, DND suppression, a CLI, and a determinism test. Everything it depends
on (records, atomic writes, argument-list runners, the pipeline) already exists, so it is additive.

---

## 8. Part 7 — not started, and its release task contradicts the repo's own policy

- **Settings Themes page**: absent. 15 pages exist (`home, appearance, glass, animations, fonts, bar,
  display, sound, shortcuts, startup, power, features, backup, contact, about`); no group/card/detail
  view, no Undo token, no engine control, no pack import/export row.
- **Shortcuts**: 4 of the 10 requested combinations are taken (§1 #1). `Super+Tab` and `Super+Ctrl+S/K/M`
  and `Super+Ctrl+Left/Right` are free.
- **Installer**: no `--themes`, `--engine`, `--no-sounds`, `--dry-run`, `--resume`; no themes stage at all.
  `docs/PACKAGES-VERIFIED.md` does not exist (the PDF asks for it with a date).
- **Docs**: `THEMES-USER-GUIDE.md`, `THEMES-DEVELOPER-GUIDE.md`, `PERFORMANCE.md`, `docs/themes/QA.md`,
  `RELEASE-NOTES.md` — none exist.
- **`tools/audit_themes.py`** — does not exist. The PDF's list of ten assertions is good and each one is
  checkable today (six packs, per-pack file set, every event, every variant, no hex outside `Theme.qml`,
  no third-party names in UI strings, no default network call, no remote/adult image source, 26-letter
  map, statuses match QA, versions agree).
- **Release**: "bump the version once" conflicts with `VERSION` 0.5.0 and the `pyproject.toml` copy that a
  test keeps in step; and "do not push tags" is right.

---

## 9. What the plan does not say, and should — the five bugs a build would inherit

These are from the repository, not the PDF. Any part of the PDF built on top of them inherits them.

| Id | Finding | Evidence | Consequence for the PDF's work |
| --- | --- | --- | --- |
| A1 | **`iarch-theme apply` exits 2 without Jinja2**, and neither installer installs it | `render_gtk_css.py:369-394`; `install.sh:2190` installs `python-jsonschema python-pillow` only; `/usr/bin/python3 iarch/cli/theme.py apply midnight-glass --dry-run` → exit 2 | T5's "six packs apply", T7's "apply/undo works" and T6's whole pipeline cannot run on a fresh install |
| A2 | **19 tests red on `main`; CI's 9 later gate steps are skipped, not passed** | Earlier audit; CI run 47503536755 stops at *Run the Python unit tests* | T7's "CI is green including `tools/audit_themes.py`" is unreachable until these are green |
| A3 | **`install.sh` runs 28 steps, documented as 26 in three files** | 22 `run_step` + 6 `fatal_step`, `install.sh:2252-2278` | T7 adds a themes stage; the count drifts further unless a test counts it |
| A4 | **`fedora_install.sh` is the unsafe installer** — no flags/TTY guard/preflight, 8 raw prompt loops, blanket `chown -R ~/.config` (`:1027`), `curl \| sh` (`:820`), unchecksummed "latest" download | grep + read | T7's "Fedora parity: mark what is missing without breaking the install" understates it: Fedora is behind Arch by the whole Part 6 hardening pass |
| A5 | **Stale status surfaces**: README says the Settings app and Contact page are "Part 4" (planned) while ROADMAP says ✅ landed; `iarch/{shell,cli,settings-app}/README.md` still say "reserved"/"Part 4/5" | README:32,46,50; `iarch/shell/README.md` | T7's README task will rewrite a README that is already wrong in three places |

---

## 10. What I would do, in order, if this PDF is the next milestone

The PDF's own seven-part order is sound for *building*, but it starts by re-deciding things that are
decided, and it postpones the cheap work that makes the rest trustworthy.

1. **Repair the record before building (½ day).** Correct T1 report claims 1–6 (§3), tick T2 Task 1/9 or
   say why not (§2), relabel M1 in `THEMES-MILESTONES.md`, write the two missing part reports as
   "not started", and add a `docs/PART-PROGRESS-T4/T5.md` with every PDF task as an unchecked box so the
   next session has somewhere to resume. Without this the repo's own honesty system is the thing lying.
2. **A1 and A2** — ship Jinja2 (or drop it) and green the 19 tests. Nothing in T5–T7 can be verified before
   both.
3. **Decide the two structural questions the PDF leaves open**, and write them in `DECISIONS.md`:
   (a) per-theme Hyprland output stays **Lua** (`generated/theme.lua`), not `theme.conf`;
   (b) `ishell-*` layer rules are generated by the same renderer that emits `noctalia-*`, per engine.
4. **T2 finish**: the one missing motion helper (`ChamferReveal` — the angular themes need it), then lift
   the guard only when a live session proves `sessionReady` (M1's actual gate).
5. **T3 then T4 into `surfaces/<name>/`**, with the keybind set re-derived from
   `data/keybinds.default.json` rather than the PDF (§1 #1, §5).
6. **T5 packs** with the corrected secondaries (§6) and recipes written from mood text, not from the
   screenshots; parity checklists first, so "done" can mean something.
7. **T6 sound system**, then **T7 Settings/installer/QA/`audit_themes.py`** last, as the PDF says.

The single most useful artefact the PDF is missing is a *state table*: for each of the 41 tasks, one of
Done/Todo with a link. §0 is that table; it should live in `docs/` and be regenerated, not rewritten by
hand.
