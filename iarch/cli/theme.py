#!/usr/bin/env python3
# Copyright (C) 2026 Safari — GPL-3.0-or-later
"""iarch-theme — apply one glass design preset across every surface at once.

This is the capstone the per-surface generators in this directory build toward.
``gen_glass_lua``, ``gen_animations_lua``, ``render_gtk_css``,
``render_kvantum``, ``gen_fontconfig`` and ``render_noctalia`` each know how to
render one surface from the design tokens and a colour preset. ``iarch-theme``
imports those render functions — it never shells out to them — and drives them
all from a single choice, so a person changes the whole desktop's palette and
intensity in one step and every surface agrees.

The contract, which docs/ARCHITECTURE.md and iarch/lib/renderers.py state:

* read user state through ``iarch.lib.configstore`` and write only generated
  files, through ``configstore.write_generated`` — never a file this project did
  not generate;
* gate on contrast first: a preset whose colours fail the WCAG floor that
  ``contrast_check`` measures is refused before anything is written (exit 1);
* render every surface, then write — if a surface fails to render or a write
  fails part way, every file already touched is put back byte for byte, so the
  desktop is never left half-themed;
* skip a file whose rendered bytes already match what is on disk, so re-applying
  the same theme neither rewrites nor re-backs-up anything;
* ask the compositor and the shell to reload with the commands verified against
  the releases this repo targets, guarded so a missing binary is a warning and
  not a failure;
* never start a desktop, and exit 0 on success, 1 when a gate refuses, 2 on a
  usage or data error.

Two things a theme nominally covers are handled with care rather than applied
blind, because the runtime mechanism could not be verified:

* The cursor. ``themes/theme.lua`` already exports the cursor through ``hl.env``
  when the session starts, and every preset in data/design/presets ships the
  same Bibata-Modern-Classic at 24px, so a reload re-exports exactly what the
  chosen preset names — applying a preset is a no-op for the cursor. iarch-theme
  verifies that agreement and, if a future preset ever names a different cursor,
  says so rather than inventing a runtime switch there is no verified call for.
* The icon theme. TODO(verify) TP-19 in docs/UNVERIFIED.md: no runtime mechanism
  to set the icon theme is verified against the toolkit releases in use — the
  ``-gtk-icon-theme`` in data/design/gtk.json is a CSS property, not the
  settings.ini key, that file is deliberately not shipped, and qt6ct is verified
  to write the style only. So iarch-theme reports the preset's icon theme and
  does not try to set it.

Usage:
    python3 iarch/cli/theme.py apply [PRESET] [--intensity NAME]
                                     [--config-home DIR] [--no-reload] [--dry-run]
    python3 iarch/cli/theme.py current [--config-home DIR]

``PRESET`` is a colour preset id from data/design/presets (default: the
``theme.colour_preset`` in the user's settings, else ``midnight-glass``).
``--intensity`` is crystal, frosted, soft or performance (default: the user's
``theme.intensity``, else the preset's own ``default_intensity``).
``--config-home`` is the live config root the surfaces are written under
(default ``~/.config``, where hyprland.lua, GTK, Kvantum, fontconfig and
Noctalia actually read them); tests point it at a temporary directory.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from iarch.lib import configstore  # noqa: E402  (repo-root import by design)
from iarch.cli import session_theme  # noqa: E402  (session pack renderer)
from iarch.cli import (  # noqa: E402  (repo-root import by design)
    contrast_check,
    gen_animations_lua,
    gen_fontconfig,
    gen_glass_lua,
    render_gtk_css,
    render_kvantum,
    render_noctalia,
    render_hyprlock,
)

DEFAULT_PRESET = "midnight-glass"
PRESET_DIR = contrast_check.PRESET_DIR
THEME_LUA = ROOT / ".config" / "hypr" / "themes" / "theme.lua"

EXIT_OK = 0
EXIT_REFUSED = 1  # a safety gate (contrast) refused the change
EXIT_USAGE = 2    # bad arguments, unknown preset/intensity, render or environment error

# The cursor themes/theme.lua exports statically through hl.env. Every preset
# ships these same values today, so applying a preset does not move the cursor;
# iarch-theme only checks the chosen preset still agrees with the static export.
_CURSOR_THEME_KEY = "XCURSOR_THEME"
_CURSOR_SIZE_KEY = "XCURSOR_SIZE"

# Verified against the releases this repo targets, so neither needs a
# TODO(verify) (see docs/UNVERIFIED.md):
#   hyprctl reload             — Hyprland v0.57.2, docs/hyprctl.1.rst: "Force a
#                                reload of the config file."
#   noctalia msg config-reload — Noctalia v5.4.1, src/cli/schema_msg.h:472, the
#                                configReload subcommand under `msg`.
# Both are guarded by shutil.which and run non-fatally: a desktop without them
# on PATH (a chroot, CI, a fresh install before the session runs) is a warning.
RELOAD_COMMANDS: Tuple[Tuple[str, ...], ...] = (
    ("hyprctl", "reload"),
    ("noctalia", "msg", "config-reload"),
)
RELOAD_TIMEOUT_SECONDS = 30

# A render or data failure from any surface is a usage/data error (exit 2), the
# same class of failure the individual generators report.
RENDER_ERRORS = (
    contrast_check.ContrastError,
    gen_glass_lua.GlassError,
    gen_animations_lua.AnimationError,
    render_gtk_css.GtkError,
    render_kvantum.KvantumError,
    gen_fontconfig.FontconfigError,
    render_noctalia.NoctaliaError,
    render_hyprlock.HyprlockError,
)


class ThemeError(RuntimeError):
    """A usage or data problem: unknown preset, bad path, unreadable settings."""


class RefusedError(RuntimeError):
    """A safety gate refused to apply the theme; nothing was written."""


# ---------------------------------------------------------------- small helpers


def label(path: Path) -> str:
    """A path for a message: repository-relative when it is inside the repo."""
    return path.relative_to(ROOT).as_posix() if path.is_relative_to(ROOT) else str(path)


def display(path: Path) -> str:
    """A path for a message: collapsed under ``~`` when it is in the home dir."""
    try:
        return "~/" + path.relative_to(Path.home()).as_posix()
    except ValueError:
        return str(path)


def _say(message: str) -> None:
    print(message)


def _warn(message: str) -> None:
    print(f"warning: {message}", file=sys.stderr)


# ---------------------------------------------------------------- user settings


def _user_theme(env: Optional[Dict[str, str]]) -> Tuple[Optional[str], Optional[str]]:
    """The ``theme.*`` the user actually wrote, ignoring repository defaults.

    Reading the raw user file rather than ``configstore.load`` keeps the two
    fallbacks distinct: a colour preset the user never chose falls back to
    ``midnight-glass``, but an intensity the user never chose falls back to the
    *preset's own* ``default_intensity`` rather than to the repository default,
    so a preset that ships ``crystal`` is applied at ``crystal`` until the
    person says otherwise.
    """
    path = configstore.user_path("settings", env)
    if not path.is_file():
        return None, None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None, None
    theme = data.get("theme") if isinstance(data, dict) else None
    if not isinstance(theme, dict):
        return None, None
    colour = theme.get("colour_preset")
    intensity = theme.get("intensity")
    return (
        colour if isinstance(colour, str) and colour else None,
        intensity if isinstance(intensity, str) and intensity else None,
    )


def _user_animation(env: Optional[Dict[str, str]]) -> Dict[str, Any]:
    """The raw ``animation`` block ``iarch-anim`` owns, or {} when there is none.

    Read from the user's own file rather than through ``configstore.load``, which
    merges the repository defaults underneath: a value the person never chose has
    to stay indistinguishable from a value they did, or this command would report
    a divergence that does not exist.
    """
    path = configstore.user_path("settings", env)
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    animation = data.get("animation") if isinstance(data, dict) else None
    return animation if isinstance(animation, dict) else {}


def _user_reduce_motion(env: Optional[Dict[str, str]]) -> bool:
    """The ``animation.reduce_motion`` switch ``iarch-anim`` records.

    A missing or malformed file means motion stays on, which is the state a fresh
    install is in and the state every generated payload in this repository was
    rendered in.
    """
    return bool(_user_animation(env).get("reduce_motion"))


def _animation_divergence(tokens: Dict[str, Any], intensity: str,
                          env: Optional[Dict[str, str]]) -> List[str]:
    """What ``iarch-theme apply`` is about to overwrite that ``iarch-anim`` set.

    The two commands own different halves of one file on purpose: a theme apply
    renders the preset the intensity is paired with, and ``iarch-anim`` renders
    the preset, speed and per-event toggles a person chose. That separation is
    only safe if it is audible, because the alternative is a colour change that
    silently puts 380ms workspace slides back.
    """
    recorded = _user_animation(env)
    if not recorded:
        return []
    paired = gen_animations_lua.preset_for_intensity(tokens, intensity)
    notes: List[str] = []
    preset = recorded.get("preset")
    if isinstance(preset, str) and preset and preset != paired:
        notes.append(f"animation.preset={preset!r}, which this apply replaces with the "
                     f"{paired!r} preset the {intensity} intensity is paired with")
    speed = recorded.get("speed")
    if isinstance(speed, (int, float)) and not isinstance(speed, bool) and float(speed) != 1.0:
        notes.append(f"animation.speed={speed}, which this apply resets to 1.0")
    overrides = recorded.get("event_overrides")
    if isinstance(overrides, dict) and overrides:
        notes.append(f"{len(overrides)} per-event override(s) in animation.event_overrides, "
                     f"which this apply drops")
    return notes


def _resolve_reduce_motion(choice: Optional[str],
                           env: Optional[Dict[str, str]]) -> Tuple[bool, str]:
    """Settle whether the GTK sheets render with their durations zeroed.

    Returns the flag and where it came from, because the difference matters when
    reporting: ``auto`` means the compositor-side switch decided, and that switch
    belongs to ``iarch-anim``, not to this command.
    """
    if choice == "on":
        return True, "--reduce-motion on"
    if choice == "off":
        return False, "--reduce-motion off"
    recorded = _user_reduce_motion(env)
    # Not called a repository default, even though false is what
    # data/settings.default.json carries: `current` reports "repository default"
    # for a theme value nobody chose, and blurring the two would make that line
    # ambiguous about which setting is unset.
    return recorded, ("settings.json animation.reduce_motion" if recorded
                      else "no animation.reduce_motion recorded")


def _resolve(colour_arg: Optional[str], intensity_arg: Optional[str],
             env: Optional[Dict[str, str]]) -> Tuple[Dict[str, Any], Dict[str, Any], str, str]:
    """Settle the effective tokens, preset, colour id and intensity name.

    Order: the command line, then what the user recorded in settings, then the
    preset's own default, then the tokens' default. An unknown preset or
    intensity is a usage error (exit 2) that names the valid choices.
    """
    tokens = gen_glass_lua.load_tokens()
    user_colour, user_intensity = _user_theme(env)
    colour = colour_arg or user_colour or DEFAULT_PRESET

    if not (PRESET_DIR / f"{colour}.json").is_file():
        known = ", ".join(sorted(p.stem for p in PRESET_DIR.glob("*.json")))
        raise ThemeError(f"unknown colour preset {colour!r}; data/design/presets holds: {known}")
    preset = gen_glass_lua.load_preset(tokens, colour)  # also checks the id matches

    intensity = (intensity_arg or user_intensity
                 or preset.get("default_intensity") or tokens.get("default_intensity", "frosted"))
    if intensity not in tokens["intensities"]:
        known = ", ".join(sorted(tokens["intensities"]))
        raise ThemeError(f"unknown intensity {intensity!r}; the tokens define: {known}")
    return tokens, preset, colour, intensity


# ---------------------------------------------------------------- safety gates


def _contrast_gate(colour: str, preset: Dict[str, Any]) -> Tuple[int, float]:
    """Refuse a preset that fails the WCAG floor; report the gate when it passes.

    This runs before anything is rendered or written, so a preset that cannot be
    applied accessibly never touches the desktop. Pairs contrast_check marks
    ``info`` (a decorative hairline, the terminal's dim colours) are measured but
    never gated, exactly as contrast_check itself treats them.
    """
    results = contrast_check.evaluate(preset)
    failed = [r for r in results if r.kind != "info" and not r.passed]
    if failed:
        detail = "; ".join(f"{r.label} {r.ratio:.2f}:1 < {r.minimum:.1f}" for r in failed)
        raise RefusedError(
            f"contrast gate refused {colour!r} — "
            f"{len(failed)} pair(s) below the WCAG floor: {detail}")
    gated = sum(1 for r in results if r.kind != "info")
    lowest = min((r.ratio for r in results if r.kind != "info"), default=0.0)
    return gated, lowest


def _cursor_in_theme_lua() -> Tuple[Optional[str], Optional[int]]:
    """The cursor themes/theme.lua exports statically, read from the committed file."""
    try:
        text = THEME_LUA.read_text(encoding="utf-8")
    except OSError:
        return None, None
    theme = re.search(rf'"{_CURSOR_THEME_KEY},([^"]+)"', text)
    size = re.search(rf'"{_CURSOR_SIZE_KEY},(\d+)"', text)
    return (theme.group(1) if theme else None, int(size.group(1)) if size else None)


def _report_cursor(preset: Dict[str, Any]) -> None:
    """Confirm the preset's cursor is the one theme.lua re-exports on reload."""
    cursor = preset.get("cursor") or {}
    want_theme, want_size = cursor.get("theme"), cursor.get("size")
    static_theme, static_size = _cursor_in_theme_lua()
    if static_theme is None or static_size is None:
        _warn(f"could not read the static cursor from {label(THEME_LUA)}; skipped the cursor check")
        return
    if (want_theme, want_size) == (static_theme, static_size):
        _say(f"cursor: {static_theme} {static_size}px — themes/theme.lua exports it through "
             "hl.env, so the reload re-applies it (unchanged)")
        return
    # A future preset could name a different cursor. There is no verified call to
    # change XCURSOR_THEME/HYPRCURSOR_THEME on a running session, so iarch-theme
    # does not invent one; it says the session cursor stays the static export.
    _warn(f"preset cursor {want_theme} {want_size}px differs from the static "
          f"{static_theme} {static_size}px in themes/theme.lua; iarch-theme does not switch the "
          f"cursor at runtime, so the session cursor stays {static_theme} {static_size}px")


def _report_icon(preset: Dict[str, Any]) -> None:
    """Report the preset's icon theme without applying it (no verified mechanism)."""
    theme = (preset.get("icons") or {}).get("theme")
    if not theme:
        return
    # TODO(verify) TP-19: setting the icon theme at runtime is not verified
    # against the toolkit releases in use, so this reports and does not apply.
    _say(f"icon theme: {theme} — reported, not applied (no verified runtime mechanism; "
         "TODO(verify) TP-19 in docs/UNVERIFIED.md)")


# ---------------------------------------------------------------- the render plan


def _rendered(path: Path, body: str) -> str:
    """Exactly the bytes ``configstore.write_generated`` will put on disk."""
    if path.suffix == ".json":
        data = json.loads(body)
        return json.dumps({"_generated": configstore.GENERATED_HEADER, **data},
                          indent=2, ensure_ascii=False) + "\n"
    return f"{configstore.header_for(path)}\n{body}\n"


def _plan(tokens: Dict[str, Any], preset: Dict[str, Any], intensity: str,
          config_home: Path, reduce_motion: bool = False) -> List[Tuple[Path, str, str]]:
    """Render every surface under ``config_home``; return (path, body, rendered).

    The Hyprland files go where hyprland.lua reads them (``$HOME/.config/hypr``),
    and each toolkit's files go where that toolkit reads them, so the render
    reaches the live session rather than iarch's own config dir. Nothing here
    writes: it only produces bytes, so a failure in any one surface leaves the
    desktop untouched.
    """
    targets: List[Tuple[Path, str, str]] = []

    def add(path: Path, body: str) -> None:
        targets.append((path, body, _rendered(path, body)))

    # Hyprland: the glass decoration/general block and the animation tree, both
    # required last by theme.lua / animations.lua through a pcall.
    add(config_home / "hypr" / "generated" / "glass.lua",
        gen_glass_lua.build(tokens, preset, intensity))
    add(config_home / "hypr" / "generated" / "animations.lua",
        gen_animations_lua.build(tokens, gen_animations_lua.load_surface(), intensity,
                                 reduce_motion=reduce_motion))

    # GTK 4 and GTK 3, each under its own gtk-<v>.0 directory. reduce_motion is
    # passed down rather than left to GTK 4's prefers-reduced-motion media query,
    # because GTK 3 cannot parse @media at all and would otherwise keep fading
    # whatever the compositor side had already been told to stop moving.
    gtk_surface = render_gtk_css.load_surface()
    for version in render_gtk_css.VERSIONS:
        path, body = render_gtk_css.targets_for(
            version, tokens, preset, gtk_surface, intensity, config_home / f"gtk-{version}.0",
            reduce_motion=reduce_motion)
        add(path, body)

    # Kvantum: the pointer file and the theme it names.
    targets.extend(
        (p, b, _rendered(p, b)) for p, b in render_kvantum.targets_for(
            tokens, render_kvantum.load_surface(), preset, intensity, config_home / "Kvantum"))

    # fontconfig: global, so it takes no preset or intensity.
    targets.extend(
        (p, b, _rendered(p, b)) for p, b in gen_fontconfig.targets_for(
            tokens, gen_fontconfig.load_surface(), config_home / "fontconfig"))

    # Noctalia: the shell config and the palette it selects.
    targets.extend(
        (p, b, _rendered(p, b)) for p, b in render_noctalia.user_targets(
            tokens, render_noctalia.load_surface(), preset, intensity, config_home / "noctalia"))

    # hyprlock: the session-lock surface, and the hypridle fallback that ships
    # unlaunched. Both live next to hyprland.lua because that is where hyprlock
    # and hypridle look for them, not in iarch's own config dir. The lock screen
    # is intensity-dependent -- its blur *is* the intensity's blur recipe -- so it
    # has to be re-rendered here rather than left to a one-off command.
    targets.extend(
        (p, b, _rendered(p, b)) for p, b in render_hyprlock.user_targets(
            tokens, preset, intensity, config_home / "hypr"))

    return targets


def _on_disk_equals(path: Path, rendered: str) -> bool:
    """True when ``path`` already holds exactly ``rendered``."""
    try:
        return path.is_file() and path.read_text(encoding="utf-8") == rendered
    except (OSError, UnicodeDecodeError):
        return False


def _write_all(writes: Sequence[Tuple[Path, str]], env: Optional[Dict[str, str]]) -> List[Path]:
    """Write every target, or put them all back byte for byte if any write fails."""
    snapshot: Dict[Path, Optional[bytes]] = {
        path: (path.read_bytes() if path.is_file() else None) for path, _ in writes}
    try:
        for path, body in writes:
            configstore.write_generated(path, body, env)
    except BaseException:
        for path, original in snapshot.items():
            try:
                if original is None:
                    path.unlink(missing_ok=True)
                else:
                    path.write_bytes(original)
            except OSError:
                pass
        raise
    return [path for path, _ in writes]


# ---------------------------------------------------------------- reload + settings


def _reload(env: Optional[Dict[str, str]], dry_run: bool, no_reload: bool) -> None:
    """Ask the compositor and the shell to re-read their config, non-fatally."""
    if no_reload:
        _say("reload: skipped (--no-reload)")
        return
    if dry_run:
        _say("reload: skipped (dry run)")
        return
    for command in RELOAD_COMMANDS:
        printable = " ".join(command)
        if shutil.which(command[0]) is None:
            _warn(f"{command[0]} not found on PATH; skipped `{printable}` "
                  "(is the session running?)")
            continue
        try:
            subprocess.run(command, check=False, timeout=RELOAD_TIMEOUT_SECONDS,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except (OSError, subprocess.SubprocessError) as exc:
            _warn(f"reload: `{printable}` failed: {exc}")
        else:
            _say(f"reload: ran `{printable}`")


def _persist(colour: str, intensity: str, env: Optional[Dict[str, str]]) -> Tuple[Path, bool]:
    """Record the applied theme in the user's settings; return (path, changed).

    ``configstore.load`` returns the repository defaults with the user's file
    merged on top, so saving that document back keeps every key the user already
    had and fills in the rest, and the file it writes always validates against
    data/schemas/settings.schema.json. Only ``theme`` is changed here; the coarse
    Part-1 ``preset`` and ``effects`` switches are left as they are, and
    reconciling the two is Part 4 settings-app work.

    Re-applying the theme that is already recorded is a no-op: it neither rewrites
    the file nor rotates a backup, matching how the generated files are skipped
    when their bytes already match.
    """
    path = configstore.user_path("settings", env)
    user_colour, user_intensity = _user_theme(env)
    if path.is_file() and user_colour == colour and user_intensity == intensity:
        return path, False
    settings = configstore.load("settings", ROOT, env)
    settings["theme"] = {"colour_preset": colour, "intensity": intensity}
    return configstore.save("settings", settings, env), True


# ---------------------------------------------------------------- subcommands


def _config_home(raw: str) -> Path:
    home = Path(raw).expanduser()
    if not home.is_absolute():
        raise ThemeError(f"--config-home must be an absolute path: {raw!r}")
    return home


def planned_paths(preset: Optional[str] = None, intensity: Optional[str] = None, *,
                  config_home: Optional[Path] = None, env: Optional[Dict[str, str]] = None,
                  reduce_motion: str = "auto") -> List[Path]:
    """Every file ``apply`` would write, without writing any of them.

    The settings application needs this list before it runs ``apply``, because the
    apply pipeline backs up every file a change touches and reads each one back
    afterwards: a change that could not name its own files is a change with no
    restore point. Asking the tool is the only way the list can be right, since it is
    the tool that decides which surfaces a preset reaches -- a copy of it here would
    be a second opinion that drifts the first time a surface is added.

    Resolution is the same one ``apply`` does (command line, then the user's
    settings, then the preset's own default, then the tokens'), so the list is the
    one the run that follows will produce.
    """
    environ = dict(os.environ if env is None else env)
    home = Path(config_home) if config_home else _config_home(str(Path.home() / ".config"))
    tokens, resolved, _colour, resolved_intensity = _resolve(preset, intensity, environ)
    reduced, _from = _resolve_reduce_motion(reduce_motion, environ)
    return [path for path, _body, _rendered
            in _plan(tokens, resolved, resolved_intensity, home, reduce_motion=reduced)]


def cmd_apply(args: argparse.Namespace, env: Dict[str, str]) -> int:
    from iarch.lib import session_lock
    if args.dry_run:
        return _cmd_apply_locked(args, env)
    with session_lock.session_lock(env):
        from iarch.cli import session_guard, theme_records
        session_guard.assert_ready(env)
        try:
            selected = theme_records.read_selection(env)
        except (OSError, ValueError) as exc:
            raise ThemeError(f'cannot read theme selection: {exc}') from exc
        if selected['engine'] != 'classic':
            raise RefusedError('legacy Classic preset apply is unavailable while a Dynamic theme is selected')
        from iarch.cli import theme_legacy_transaction
        return theme_legacy_transaction.apply(args, env)


def _cmd_apply_locked(args: argparse.Namespace, env: Dict[str, str]) -> int:
    config_home = _config_home(args.config_home)
    # Fail before touching the desktop. A settings file nobody can parse is
    # knowable right now, and this command writes eleven generated files before it
    # records anything, so discovering it at the end would leave a session
    # re-rendered under a state that was never saved.
    configstore.load("settings", ROOT, env)
    tokens, preset, colour, intensity = _resolve(args.preset, args.intensity, env)
    reduce_motion, reduce_from = _resolve_reduce_motion(args.reduce_motion, env)

    _say(f"iArch by Safari — apply {colour!r} at {intensity!r} intensity")
    gated, lowest = _contrast_gate(colour, preset)
    _say(f"contrast gate: {gated} gated pair(s), lowest {lowest:.2f}:1 — pass")
    if reduce_motion:
        _say(f"reduce motion:   on ({reduce_from}) — GTK transitions render at 0ms")
    for note in _animation_divergence(tokens, intensity, env):
        _warn(f"iarch-anim recorded {note}; `iarch-anim current` shows the state it owns")

    targets = _plan(tokens, preset, intensity, config_home, reduce_motion=reduce_motion)
    _report_cursor(preset)
    _report_icon(preset)

    writes: List[Tuple[Path, str]] = []
    skips: List[Path] = []
    for path, body, rendered in targets:
        if _on_disk_equals(path, rendered):
            skips.append(path)
        else:
            writes.append((path, body))

    if args.dry_run:
        for path, _ in writes:
            _say(f"  would write  {display(path)}")
        for path in skips:
            _say(f"  unchanged    {display(path)}")
        _say(f"[dry-run] {len(writes)} file(s) to write, {len(skips)} unchanged; "
             "no settings change, no reload")
        return EXIT_OK

    for path, _ in writes:
        _say(f"  write        {display(path)}")
    for path in skips:
        _say(f"  unchanged    {display(path)}")
    written = _write_all(writes, env)

    settings_path, changed = _persist(colour, intensity, env)
    verb = "recorded" if changed else "already recorded"
    _say(f"settings: {verb} theme.colour_preset={colour}, theme.intensity={intensity} "
         f"in {display(settings_path)}")

    _reload(env, dry_run=False, no_reload=args.no_reload)
    _say(f"applied {colour!r} at {intensity!r}: wrote {len(written)}, unchanged {len(skips)}")
    return EXIT_OK


def cmd_current(args: argparse.Namespace, env: Dict[str, str]) -> int:
    config_home = _config_home(args.config_home)
    _tokens, preset, colour, intensity = _resolve(None, None, env)
    user_colour, user_intensity = _user_theme(env)
    reduce_motion, reduce_from = _resolve_reduce_motion(None, env)

    _say("iArch by Safari — current theme")
    _say(f"  colour preset: {colour}" + ("" if user_colour else "   (repository default)"))
    _say(f"  intensity:     {intensity}" + ("" if user_intensity else "   (preset default)"))
    _say(f"  reduce motion: {'on' if reduce_motion else 'off'}   ({reduce_from})")
    _say(f"  config home:   {display(config_home)}")
    cursor = preset.get("cursor") or {}
    _say(f"  cursor:        {cursor.get('theme')} {cursor.get('size')}px "
         "(static in themes/theme.lua, re-applied on reload)")
    icons = preset.get("icons") or {}
    _say(f"  icon theme:    {icons.get('theme')} (reported, not applied — TODO(verify) TP-19)")
    _say(f"  settings file: {display(configstore.user_path('settings', env))}")
    return EXIT_OK


# ---------------------------------------------------------------- entry point


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="iarch-theme", description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)

    default_home = str(Path.home() / ".config")

    sub.add_parser("list", help="list the six session theme packs")

    apply_p = sub.add_parser(
        "apply",
        help="apply a six-theme session pack (legacy glass presets remain available)",
    )
    apply_p.add_argument("preset", nargs="?",
                         help="session theme id (greenhouse, amber-bloom, neon-rain, "
                              "forest-night, violet-glass, crimson-silk) or legacy glass preset id")
    apply_p.add_argument("--intensity",
                         help="crystal, frosted, soft or performance (default: settings "
                              "theme.intensity, else the preset's own default_intensity)")
    apply_p.add_argument("--reduce-motion", choices=("on", "off", "auto"), default="auto",
                         help="render the GTK sheets with every transition at 0ms. 'auto' "
                              "(the default) follows animation.reduce_motion in settings.json, "
                              "which is the switch `iarch-anim reduce-motion` owns")
    apply_p.add_argument("--config-home", default=default_home,
                         help=f"live config root to write under (default {default_home})")
    apply_p.add_argument("--no-reload", action="store_true",
                         help="write the files but do not ask the compositor or shell to reload")
    apply_p.add_argument("--no-transition", action="store_true",
                         help="compatibility option; Classic presets do not use Dynamic transitions")
    apply_p.add_argument("--dry-run", action="store_true",
                         help="render and report only; write nothing, change no settings, "
                              "reload nothing")
    apply_p.set_defaults(func=cmd_apply)

    current_p = sub.add_parser("current", help="show the selected session theme")
    current_p.add_argument("--config-home", default=default_home,
                           help=f"live config root (default {default_home})")
    current_p.set_defaults(func=cmd_current)

    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    values = list(sys.argv[1:] if argv is None else argv)
    # Pack operations do not change the established Classic command routes.
    if values and (values[0] in ("validate", "export", "import", "preview")
                   or (values[0] in ("list", "current") and "--json" in values)):
        from iarch.cli import theme_pack_cli
        return theme_pack_cli.main(values)
    if values == ["list"]:
        from iarch.cli import theme_pack_cli
        return theme_pack_cli.main(values)
    if values == ["current"]:
        from iarch.cli import theme_pack_cli, theme_records
        if theme_records.read_selection().get("engine") == "dynamic":
            return theme_pack_cli.main(values)
    if values and values[0] in ("rollback", "recover"):
        from iarch.cli import theme_pack_cli
        return theme_pack_cli.main(values)
    if values and values[0] == "apply" and len(values) > 1:
        from iarch.cli import theme_packs
        dynamic_ids = {item["id"] for item in theme_packs.catalogue()["dynamic"]}
        if values[1] in dynamic_ids or values[1] == "dynamic-reference":
            from iarch.cli import theme_pack_cli
            return theme_pack_cli.main(values)
    # The six closed session-pack ids take precedence over the older glass
    # preset catalogue. The older subcommands remain available for the
    # intensity/settings machinery that still imports cmd_apply directly.
    if values and (
        (values[0] == "list" and len(values) == 1)
        or (values[0] == "current" and len(values) == 1)
        or (values[0] == "apply" and len(values) > 1
            and values[1] in session_theme.theme_ids())
    ):
        return session_theme.main(values)
    args = build_parser().parse_args(values)
    env = os.environ
    try:
        return args.func(args, env)
    except RefusedError as exc:
        print(f"iarch-theme: {exc}", file=sys.stderr)
        return EXIT_REFUSED
    except (ThemeError, configstore.ConfigError, OSError) + RENDER_ERRORS as exc:
        print(f"iarch-theme: {exc}", file=sys.stderr)
        return EXIT_USAGE


if __name__ == "__main__":
    sys.exit(main())
