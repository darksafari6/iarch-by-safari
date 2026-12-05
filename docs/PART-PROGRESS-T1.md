# Part 1 progress — strategy, engine decision and Theme Packs

Rewritten for the second pass of Part 1 (2026-12-05). The first pass ticked all
nine boxes while the acceptance item *"all existing tests pass"* was false and
three of its own claims had gone stale; this file now lists the tasks of the part
as the build plan states them, what each one needs, and the evidence that closes
it. A box is ticked only when the evidence line is true of this commit.

- [x] **Task 1 — engine decision, one-shell switch, doctor.**
      `docs/THEMES-ARCHITECTURE.md`; `shell_switch.py` + `shell_handoff.py` +
      `engine_state.py` + `engine_steps.py`; `iarch-shell-switch status|to|rollback|recover`;
      `iarch-doctor shell`. Guarded: the Dynamic entry point carries
      `IARCH_SHELL_SKELETON_NOT_READY` and `_preflight` refuses it. Fake-tested end to end
      (stop → release → start → claim → verify), including rollback. UNTESTED-LIVE (LIVE-01).
- [x] **Task 2 — Theme Pack format and schemas.**
      `data/schemas/theme-pack*.schema.json` (9), `data/themes/dynamic-reference/` (7 files +
      a wallpaper recipe), unknown keys rejected, 2 MB / no-executable / no-symlink / no-absolute-path
      archive rules, export → import round trip tested.
- [x] **Task 3 — repository layout.**
      `iarch/shell/{services,runtime,components,surfaces}`, `data/themes/`, `assets/sounds/`,
      `docs/themes/`, each with a README; QML line budget asserted; layout tests.
      **Surfaces are boundaries only** — six README files and no QML — which is Part 3/4 work and is
      recorded as such in `PART-REPORT-T3.md`.
- [x] **Task 4 — `iarch-theme` and the transactional apply.**
      `list|apply|current|validate|export|import|preview|rollback|recover`; Classic and Dynamic route
      through one entry point; staged writes, journalled steps, byte-level rollback, `--dry-run`,
      `--no-transition`. **The apply pipeline is now runnable on a host without Jinja2** (see Task 8).
      UNTESTED-LIVE for the live compositor/IPC half.
      **The apply pipeline ran for the first time in this pass** (`apply midnight-glass --dry-run`,
      exit 0, 11 files, on a python without Jinja2); before that it exited 2 on every host, because
      both GTK sheets were Jinja2-only and no installer adds Jinja2.
- [x] **Task 5 — state, overrides and status records.**
      `~/.config/iarch/theme.json`, `theme-overrides.json` with schema + migration,
      `data/design/themes.json` → generated `docs/themes/STATUS.md`, drift test.
- [x] **Task 6 — legal and asset policy.**
      `docs/THEMES-ASSETS.md` rewritten from 33 lines to a policy with a rule-to-enforcement table:
      wallpapers (procedural recipes, seeds, 4K, 600 KB, mean luminance < 0.14), sounds (none shipped,
      and why the validator only demands a file for an enabled event), fonts (four OFL families, one per
      role, licence beside each), icons (Lucide ISC/MIT; the *desktop* icon theme is reported and not
      set — TP-19), previews (800×450 palette diagram, written atomically, labelled illustrative), and
      third-party adaptation through `branding/notices.json`.
- [x] **Task 7 — milestones and gates.**
      `docs/THEMES-MILESTONES.md` corrected: M1 is scoped to this part's *deliverables*, with a new
      gate row for the runnable-shell milestone (previously mislabelled as Part 2, which would claim a
      milestone a skeleton cannot meet).
- [x] **Task 8 — tests and repository gates.**
      `python -m unittest discover -s tests -p 'test_*.py'` → **2,580 tests, OK (16 skipped)**, which
      is the acceptance item this part had never met (it was 11 failures + 8 errors). The one added
      skip is `jsonschema`-gated, not Jinja2-gated. Six shell suites, `bash -n`, warning-level
      `shellcheck` and every `--check` generator pass. `tests/test_theme.py` no longer skips its apply
      tests when Jinja2 is missing: 46 tests, 4 skips, on a system python with no third-party packages.
- [x] **Acceptance review and this report.** `docs/PART-REPORT-T1.md` rewritten against the tree.

## Not claimed by this part

The Dynamic engine cannot start (guard), so nothing in Part 1 proves a rendered surface. Every live
claim is `LIVE-01` in `docs/UNVERIFIED.md`. The surfaces of Parts 3 and 4, the six packs of Part 5, the
sound system of Part 6 and the Settings Themes page of Part 7 are out of scope and are recorded as
unstarted in their own progress files.
