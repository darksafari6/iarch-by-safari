# Part 1 report — engine, pack format and theme foundations

Scope: the nine tasks of Part 1. This report is written against the tree at the
commit that carries it, and every number in it was produced by running something,
not by reading the previous report. Where a claim is about a live session it says
UNTESTED-LIVE and points at `docs/UNVERIFIED.md`.

The previous version of this file was wrong in three ways, and they are worth
naming once because each is the same failure — a status written one pass ahead of
the code:

1. It reported a **Themes** settings page and a first-run welcome tour as the
   Dynamic opt-in. There is no `themes` page in the pages registry. The opt-in
   lives in **Appearance → "Allow experimental Dynamic themes"** (a switch row) and
   in a welcome group on **Home** whose button is `themes.complete_welcome`.
2. It reported installer integration as complete. `install.sh`'s
   `install_dynamic_shell`, at line 2190, installs `quickshell`, `python-jsonschema`
   and `python-pillow` and links the config; it does not install Jinja2, which
   meant `iarch-theme apply` exited 2 on every host it produced.
3. It reported 2,537 passing tests. The suite on this branch was 2,568 tests with
   11 failures and 8 errors.

## Tasks and evidence

| Task | Status | Evidence |
| --- | --- | --- |
| 1. Engine decision, one-shell switch, doctor | Done; UNTESTED-LIVE | `THEMES-ARCHITECTURE.md` (224 lines) and decisions `D-T1-01`…`D-T1-12` in `DECISIONS.md` fix the second engine as iArch Shell on Quickshell, one engine and one notification server at a time, Classic default. `shell_switch.py` + `shell_handoff.py` + `engine_state.py` + `engine_steps.py` implement a journalled stop → release → start → claim → verify handoff with a D-Bus owner check at each phase; `iarch-shell-switch status\|to\|rollback\|recover` and `iarch-doctor shell` drive and inspect it. Fake-tested end to end, including both directions and rollback. The Dynamic entry point carries `IARCH_SHELL_SKELETON_NOT_READY` and `_preflight` refuses it, so no test here starts a shell. The opt-in is the Appearance switch and the Home welcome group named above, off by default |
| 2. Pack format | Done | `data/schemas/theme-pack*.schema.json` (9 schemas, `additionalProperties: false`), `data/themes/dynamic-reference/` (7 manifests + a wallpaper recipe), unknown-key rejection, and archive rules enforced in `theme_pack_validate._inventory` and `theme_pack_archive`: 2 MB per file, 8 MB unpacked, 2 MB compressed, 256 members, no symlinks, no hard links, no executables, no absolute paths or `..`. Export → import → apply round trip tested |
| 3. Repository layout | Done, as boundaries | `iarch/shell/{shell.qml,ShellCore.qml,Gallery.qml,services/,runtime/,components/,surfaces/}`, `data/themes/`, `assets/{sounds,fonts,icons,wallpapers}/`, `docs/themes/`, each folder with a README; QML line budgets asserted. **`surfaces/` holds seven READMEs and no QML** — those are Parts 3–4 |
| 4. `iarch-theme` and the transactional apply | Done for the pipeline; UNTESTED-LIVE for the live half | `list`, `apply`, `current`, `validate`, `export`, `import`, `preview`, `rollback`, plus `recover`. Classic and Dynamic route through one entry point (`theme.py` → `theme_pack_cli.py`). Staged writes, journalled steps, byte-level rollback, `--dry-run`, `--no-transition`. **The apply pipeline ran for the first time in this pass** — see "The blocker that was real" below |
| 5. Records and overrides | Done | `~/.config/iarch/theme.json` written atomically through `configstore`, `theme-overrides.json` with a schema and a migration path, `data/design/themes.json` → generated `docs/themes/STATUS.md` with a drift test (`gen_theme_status`) |
| 6. Legal and asset policy | Done | `THEMES-ASSETS.md`, rewritten from 33 lines: wallpapers, sounds, fonts, icons, previews, third-party adaptation, each with the code that enforces it and the budgets it is held to. See "Assets" below |
| 7. Milestones and gates | Done | `THEMES-MILESTONES.md` now separates the Part 1 foundation (**M0**, met) from M1 (*engine and runtime*, **not met** — the skeleton refuses to start) instead of labelling M1 with Part 2's deliverables while Part 2 shipped a skeleton |
| 8. Tests and gates | Done | `python -m unittest discover -s tests -p 'test_*.py'` → **2,580 tests, OK (16 skipped)**, ~132 s. See "Test evidence" below |
| 9. Acceptance review and this report | Done | This file, plus `PART-PROGRESS-T1.md` rewritten task by task |

## The blocker that was real

`iarch-theme apply midnight-glass --dry-run` exited 2 with *"Jinja2 is required to
render the GTK sheets and is not installed"*. Both GTK sheets were rendered through
Jinja2, and neither installer installs it. `docs/UNVERIFIED.md` carried this as
TP-16, filed as a *documentation* gap about package names; it was a command that
could not run on any machine this repository builds.

The fix is not "add a package to two installers". `tools/template_subset.py` renders
both shipped templates from the standard library, implementing exactly the dialect
they use — dotted paths, string and number literals, macros with trimmable one-line
bodies, `if`, `set`, comments, and the `-` whitespace markers — and refusing
everything else with the file and line. `render_gtk_css.render_sheet()` keeps Jinja2
as the first path, so an installed Jinja2 changes nothing, and falls back to the
subset when `import jinja2` fails.

The equality is **proven, not asserted**: `tests/test_template_subset.py` renders
2 GTK majors × 6 presets × 4 intensities × reduce-motion on and off = 96 contexts
through both engines and compares the bytes; all 96 are identical. It also
round-trips the committed `.config/gtk-{4,3}.0/gtk.css` payload through the
fallback, so a host without Jinja2 does not see the shipped sheets as drift.

Consequences, all measured:

- `apply midnight-glass --dry-run` → exit 0, "11 file(s) to write", on `/usr/bin/python3`
  with no third-party packages.
- `render_gtk_css --check --repo` → exit 0, both sheets still match a fresh render.
- `tests/test_theme.py` lost its five `@requires_jinja` gates: **46 tests, 4 skips**
  (the 4 are `jsonschema`-gated) on that same python, where it previously skipped 31.
- TP-16 deleted from `docs/UNVERIFIED.md` and kept as a tombstone under a new
  "Closed items" section, because source comments cite the id. Jinja2 and MarkupSafe
  are reclassified `optional-dependency` in `branding/notices.json`.

The remaining dependency is honest rather than removed: `jsonschema`, `Pillow` and
the pack validator are still third-party, and `iarch-theme validate` without
`jsonschema` says exactly that and exits 1.

## The eight verbs, exercised

Run against a throwaway `HOME`, on the system python where Jinja2 is absent:

| Command | Result |
| --- | --- |
| `list` | exit 0 — Classic group with the six shipped packs |
| `current`, `current --json` | exit 0 — `forest-night`, engine `classic`, repository default |
| `apply midnight-glass --dry-run` | exit 0 — contrast gate 39 pairs min 3.79:1, 11 files, nothing written |
| `validate data/themes/dynamic-reference` | exit 0 with `jsonschema` present; exit 1 and a clear message without it |
| `export` → `import` | exported a renamed copy of the reference pack (1,776 bytes), imported it to `~/.config/iarch/themes/demo-pack` |
| `preview demo-pack` | exit 0 — 800×450 PNG at `$XDG_CACHE_HOME/iarch/theme-previews/demo-pack.png` (11,204 bytes), drawn from the pack's own palette and labelled "Illustrative only; not a live shell screenshot" |
| `rollback` | exit 1 with "no committed Classic transaction to roll back" — correct, nothing was applied |
| `preview dynamic-reference` | refused by design: the reference pack is a format example |

## Assets

`THEMES-ASSETS.md` is now a policy with a rule-to-enforcement table, and the rules
are the ones the code actually applies:

| Kind | What ships | Rule |
| --- | --- | --- |
| Wallpapers | 4 generated 4K WebP + 6 desktop WebP | Procedural recipes with seeds and palette **roles**, never colour values. `gen_wallpapers.py --check` re-derives 3840×2160, < 600 KB and mean luminance < 0.14 from the files on disk |
| Sounds | **Nothing** | `assets/sounds/` holds a README. The three event names are declared `enabled: false`, which is exactly why the pack validates: a file is required only for an enabled event. Playback exists and is bounded (`pw-play`, then `paplay`, once each, 10 s, no shell) |
| Fonts | Four OFL variable faces, one per role (Inter, Outfit, JetBrains Mono, Nunito), each with its `OFL.txt` | OFL only; packs name *roles*, never families |
| Icons | Eight Lucide SVGs + the full upstream licence | The desktop icon theme is **reported, not set** — no runtime mechanism is verified (TP-19) |
| Previews | Rendered on demand | A palette diagram, not a screenshot, and it says so |
| Third-party code | `branding/notices.json` → generated notices + `data/licenses.json` | An unestablished licence is `TODO(verify)` + a `verify_ids` row, and `tests/test_branding.py` fails if the row is missing |

## Test evidence

```
python -m unittest discover -s tests -p 'test_*.py'
Ran 2580 tests in 131.563s
OK (skipped=16)
```

Gates, all exit 0 at this commit: `tools/notices.py --check`,
`tools/iarch_brand.py --check`, `tools/branding_lint.py`,
`tools/lint_no_hex_qml.py`, `iarch/cli/iarch_keybinds.py --check`,
`tools/naming_audit.py --check`, `iarch/cli/contrast_check.py --quiet`,
`iarch/cli/render_gtk_css.py --check --repo`.

The 16 skips are environmental, not suppressed work: `jsonschema`-gated JSON-schema
tests, `Pillow`-gated render tests, and live-session tests. Two earlier passes of
this part had 19 red tests; they were fixed at the source (a fake IPC that answered
`ok` to `hello`/`ping`, and six assertions that had drifted from deliberate QML
improvements), not deleted.

## Not claimed by this part

- **M1 is not met.** The Dynamic shell refuses to start (`IARCH_SHELL_SKELETON_NOT_READY`).
  Nothing here proves a rendered surface, a live IPC swap, a Hyprland reload or a
  real GTK application changing appearance. All of that is `LIVE-01` and ENG-01…ENG-06
  in `docs/UNVERIFIED.md`.
- `iarch/shell/surfaces/` is seven READMEs — Parts 3–4.
- The six Dynamic packs are `planned` in `data/design/themes.json` — Part 5. Their
  palettes were measured during the audit and two of the six (Forest Mist 2.48:1,
  Mauve Eclipse 2.33:1) fail the 3:1 non-text contrast floor, so Part 5 has to
  adjust them rather than transcribe them.
- There is no sound generator — Part 6, and `DECISIONS.md` `D-T1-12` records why it
  was cut rather than stubbed.
- There is no Settings **Themes** page (with undo, engine switch and import/export) —
  Part 7. The Appearance switch is an opt-in, not that page.
- Screenshot parity: never claimed. Previews say they are illustrative.

## UNTESTED-LIVE: how to close it

On a disposable Arch/Hyprland session, with backups and a working Classic shell, and
only once the shell is QA-ready — do not bypass `IARCH_SHELL_SKELETON_NOT_READY` to
mark this passed:

1. `iarch-doctor shell` and `iarch-shell-switch status`; confirm exactly one shell
   and the expected `org.freedesktop.Notifications` owner.
2. Confirm a Dynamic switch is refused with the opt-in absent; enable it in
   Appearance, reopen Settings, confirm it persists without changing the shell.
3. `iarch-theme validate PATH`, `apply ID`, `current --json`, `hyprctl configerrors`;
   check generated app settings, cursor, icons and the switch sound; repeat
   Classic→Dynamic, Dynamic→Dynamic, Dynamic→Classic, and rollback.
4. Inject termination at the handoff, file, IPC and reload phases; confirm new
   mutations refuse an open journal, then `iarch-shell-switch recover` or
   `iarch-theme recover ID` twice, and that recovery refuses to overwrite an
   intervening edit.

Live bus timing, Quickshell IPC, Hyprland parsing, real applications, power loss and
installer/VM behaviour remain UNTESTED-LIVE: ENG-01…ENG-06, ENG-24, ENG-25.
