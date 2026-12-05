# Part 1 report — engine and theme foundations

## Tasks and evidence

| Task | Status | Evidence |
| --- | --- | --- |
| 1. Engine decision, switch, doctor | Done; UNTESTED-LIVE | `THEMES-ARCHITECTURE.md`, `shell_handoff.py`, `shell_switch.py`, doctor and fake process/bus tests implement guarded, journalled, verified switching and recovery. The Arch installer attempts a nonfatal toolkit install and links the experimental config without replacing existing files; Settings → Appearance and a first-run Settings welcome card offer an explicit opt-in; the tour opens on the first Settings launch and can be dismissed without enabling Dynamic. Appearance also offers installed session themes. This does not auto-launch a separate tour at login. Dynamic defaults off and the unfinished-shell guard remains in place. |
| 2. Pack format | Done | `data/schemas/theme-pack*.schema.json`, reference pack, validation and archive tests. |
| 3. Layout | Done | `iarch/shell/`, `data/themes/`, `assets/sounds/`, `docs/themes/` and layout tests; the Dynamic shell itself is experimental. |
| 4. Theme CLI and apply | Done for the guarded pipeline; UNTESTED-LIVE | `theme_transaction.py`, `theme_{engine,classic,dynamic_rollback,legacy}_transaction.py`, `theme_dynamic_recovery.py` and cross-engine tests implement staged, journalled Classic/Dynamic applies, handoffs, rollback and recovery. `--no-transition` is accepted. Switch-sound dispatch honours pack and user settings and is exercised with fakes after commit. The experimental Dynamic runtime remains guarded pending later milestone QA; complete live application refresh is unverified. In a Hyprland session legacy glass apply verifies the Classic owner and reload before commit, rolling back on failure. Offline legacy reload retains its historical best-effort behavior; `--no-reload` explicitly skips verification. |
| 5. Records | Done | `theme_records.py`, overrides schema, catalogue and status drift tests. |
| 6. Asset/legal policy | Done | `THEMES-ASSETS.md`, licence records and notices checks. |
| 7. Milestones | Done | `THEMES-MILESTONES.md` and generated theme status. |
| 8. Tests and gates | Done, with live limitations | Full Python discovery: 2,537 tests passed, 9 skipped. Bash syntax, warning-level shellcheck, six shell suites, workflow generator/schema/contrast/TOML/keybind/legacy/gitlink checks passed. Tests use fakes, not a running desktop. |

Arch package evidence: `https://archlinux.org/packages/extra/x86_64/quickshell/` lists version 0.3.2-1; `https://archlinux.org/packages/extra/any/python-jsonschema/` and `https://archlinux.org/packages/extra/x86_64/python-pillow/` list the validation and preview dependencies (checked 2026-11-09). Fedora packaging remains unverified. Installer package/config integration and the Settings widget have mock tests, not live QA. See ENG-26 in `UNVERIFIED.md`.

## Transaction behavior and limits

Cooperating switch and theme mutations share a private flock. Handoffs journal
stop/release/start/claim phases and check the D-Bus owner; `iarch-shell-switch
recover` resumes an interrupted handoff. Theme journals record steps before they
run and compensate in reverse; `iarch-theme recover ID` retries an interrupted
transaction. Both cross-engine directions and explicit rollback have fake crash
and failure tests. Journals refuse stale file edits and unresolved operations block
new cooperating mutations. A lock cannot prevent independent processes or editors
from racing. Notification history is not transferred between servers. Recovery can
fail and remains open for a later retry; power-loss behavior varies by filesystem.
Dynamic apply does not write the Classic shell configuration. A verified Dynamic
launch supplies its helper root and explicitly enables notification ownership in
the child process only; the guarded skeleton remains disabled.

The feature flag `~/.config/iarch/dynamic-engine.json` defaults false. Even with
an explicit opt-in, the existing `IARCH_SHELL_SKELETON_NOT_READY` guard prevents
production startup until the shell is ready. This is not a QA approval.
Version 0.5.0 and its Part 1 changelog entry were already recorded in the earlier
foundation work; no duplicate bump is made here.

## UNTESTED-LIVE: exact verification procedure

Use a disposable Arch/Hyprland session with backups and a working Classic shell;
do not perform these tests on a session containing important unsaved work. The
Dynamic steps require a completed, QA-ready shell and an installed valid pack;
the current skeleton intentionally refuses startup. Do not bypass that guard just
to mark the test passed.

1. Run `iarch-doctor shell` and `iarch-shell-switch status`; check the process
   list and `busctl --user status org.freedesktop.Notifications` show exactly one
   Classic shell and the expected notification owner. Send a notification and note
   that history is not expected to migrate.
2. Confirm a Dynamic switch/apply is refused with the opt-in absent. In Settings →
   Appearance toggle **Allow experimental Dynamic themes**, reopen Settings and
   check it persists without changing the running shell. On a fresh state directory, open Settings and confirm the Home welcome tour appears first; dismiss it, reopen Settings, and confirm the previous page is remembered. Repeat the opt-in from the Home card and use the Appearance session-theme selector to apply an installed Classic theme. Alternatively, once the
   shell is ready, create the config file with
   `mkdir -p ~/.config/iarch && printf '%s\n' '{"dynamic_engine_enabled":true}' > ~/.config/iarch/dynamic-engine.json`,
   then run `iarch-shell-switch to dynamic` and check the status, bus owner and
   process list; repeat for `iarch-shell-switch to classic` and rollback. Start a
   competing notification daemon separately and confirm refusal rather than a
   second owner.
3. With an installed valid Dynamic pack, run `iarch-theme validate PATH`, then
   `iarch-theme apply ID`, `iarch-theme current --json` and `hyprctl configerrors`.
   Check generated app settings, actual IPC swap, compositor appearance, cursor,
   icons and switch sound; repeat the apply and test Classic-to-Dynamic,
   Dynamic-to-Dynamic and Dynamic-to-Classic changes and rollback.
4. In a disposable test environment inject termination at handoff, file, IPC and
   reload phases. Before retrying, verify new mutations refuse an open journal.
   Run `iarch-shell-switch recover` for handoff interruptions, or obtain the
   transaction ID from the reported journal in `~/.local/state/iarch/transactions/`
   and run `iarch-theme recover ID` twice. Compare saved pre-test file bytes,
   selection and shell appearance, confirm `hyprctl configerrors` and exactly one
   shell/notification owner. Make an intervening edit and confirm recovery refuses
   to overwrite it. These tests do not establish actual power-loss durability.

Live bus timing, Quickshell IPC, Hyprland parsing/reload, real applications,
filesystem power loss and installer/VM behavior remain **UNTESTED-LIVE**; see
`UNVERIFIED.md` ENG-01–ENG-06 and ENG-24–ENG-25. Screenshot parity and the six
actual Dynamic packs are later milestones. Suggested commit message:
`feat: coordinate recoverable classic and dynamic theme transactions`.
