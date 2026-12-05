# Session themes

These six packs are the **Classic** engine's themes. The second engine, and the pack
format the dynamic themes are written in, are documented in
[THEMES-ARCHITECTURE.md](THEMES-ARCHITECTURE.md); nothing below changes for it.

iArch's six session themes are complete data packs. The data pack is the only
place a per-theme value is defined; the files under `~/.config` are projections
written by the theme renderer.

## The six packs

| ID | Name | Character |
| --- | --- | --- |
| `greenhouse` | Greenhouse | Warm copper over dark wood; slow, soft slide |
| `amber-bloom` | Amber Bloom | Gold on near-black; fast motion and a small pop bounce |
| `neon-rain` | Neon Rain | Violet and electric pink; medium slide and fade |
| `forest-night` | Forest Night | Quiet green on charcoal; short fade and no workspace slide |
| `violet-glass` | Violet Glass | Translucent violet glass; long blur and fade |
| `crimson-silk` | Crimson Silk | Coral-red glass and folder gold; slow pop-in and fade |

The closed ID list and repository default are in `data/themes/ids.json`.
The default is `forest-night`; that default is used only when no user choice
exists.

## Source files and schema

- `data/themes/schema.json` is the JSON Schema contract. It rejects unknown
  keys, out-of-range values, malformed colors and paths that do not match the
  theme ID.
- `data/themes/<id>.json` owns the theme's metadata, wallpaper and notification
  sound paths, Hyprland decoration, motion, Noctalia palette and layout hints (including
  supported per-surface opacity), GTK and Kvantum accent, Kitty palette,
  Starship palette name and overview style/geometry hints.
- `~/.config/iarch/theme.json` is the user's selection and has exactly this
  shape: `{"id":"<id>"}`. It is not copied into generated files as a default.
- `tools/render_theme.py` renders the saved selection. It does not change the
  selection and does not reload a running session.

Validate a pack after editing it:

```bash
python3 -m json.tool data/themes/greenhouse.json >/dev/null
python3 -m json.tool data/themes/schema.json >/dev/null
python3 -m unittest discover -s tests -p 'test_session_themes.py'
```

When `jsonschema` is installed, the renderer validates the pack against
`data/themes/schema.json` before it writes anything. Its structural and path
checks still run without that optional Python package.

The Noctalia palette uses its existing six-digit `#RRGGBB` color format. Opacity
is a separate pack value (`noctalia.surface_alpha`) applied only through existing
Noctalia `bar.default.background_opacity`, `dock.background_opacity`, and
`notification.background_opacity` settings. For example, Violet Glass stores
`surface = "#24102E"` and `surface_alpha = 0.72`; it does not put an alpha suffix
in a palette color that the pinned shell cannot parse.

## Commands

```bash
iarch-theme list
iarch-theme current
iarch-theme apply greenhouse
iarch-theme apply amber-bloom
iarch-theme apply neon-rain
iarch-theme apply forest-night
iarch-theme apply violet-glass
iarch-theme apply crimson-silk

# Render the saved choice without reloading a running session:
python3 tools/render_theme.py
```

`apply` writes `~/.config/iarch/theme.json`, renders the selected pack and
then asks the running components to reload. The saved ID is not written back
to repository defaults and a later installer render reads, rather than resets,
the saved choice.

Both `install.sh` and `fedora_install.sh` run
`python3 tools/render_theme.py` after the configuration payload is in place.
That renderer reads the saved `theme.json` and never creates or changes it.
The Fedora installer also links the same public `iarch-theme` launcher and
adds `~/.local/bin` to the existing user-session `environment.d` path.

## Generated targets

| Target | What the renderer writes |
| --- | --- |
| `hypr/generated/theme.lua` | Border colors/size, rounding, gaps, shadow, blur, inactive opacity and dim; named bezier curve and window/workspace/fade/border/layer animation leaves |
| `noctalia/palettes/iarch-active.json` | A custom palette in the same dark/light and terminal shape as the shipped `iarch-*.json` palettes |
| `noctalia/config.toml` | Selects `iarch-active`; updates only existing theme, bar, dock, Control Center, notification, shell-animation and audio keys, including supported surface opacity and the `iarch-session` sound theme |
| `kitty/theme.conf` | Foreground, background, cursor, selection and all sixteen ANSI colors |
| `starship.toml` | Selects the named palette and replaces only the marked iArch palette block |
| `gtk-3.0/gtk.css`, `gtk-4.0/gtk.css` | Replaces only the marked iArch accent block; the existing generated glass sheets stay intact |
| `Kvantum/iarch/iarch.kvconfig` | Updates supported `[GeneralColors]` color values in the existing theme |
| `iarch/sounds/active-notify.ogg`, `active-urgent.ogg` | User-visible symlinks to the selected notification sound and optional urgent sound, when assets exist |
| `~/.local/share/sounds/iarch-session/stereo/message-new-instant.ogg` | Noctalia's native notification-event symlink to `active-notify.ogg`; the installed theme inherits the freedesktop theme for missing events |

Hyprland loads the user-generated `hypr/generated/theme.lua` with `loadfile`
after the existing glass fallback; it is optional until a theme is first applied.
The Kitty include is last in `kitty.conf`, so the active theme colors win over
the base terminal include.

Noctalia v5.4.1 loads installed sound themes from
`~/.local/share/sounds/<theme-name>/stereo` and resolves notifications through
the `message-new-instant` event. The renderer selects the generated
`iarch-session` theme and links that event to the user-facing
`~/.config/iarch/sounds/active-notify.ogg`; Noctalia handles playback through
its own audio service, not the theme apply command. The theme inherits the
freedesktop sound theme when the custom event asset is not yet available.

Notification sounds remain disabled while the selected pack's OGG file is
absent. Once `assets/sounds/<id>/notify.ogg` is installed, the renderer enables
Noctalia's notification audio and points the native event at that asset. This
prevents an incomplete pack from unexpectedly playing the desktop's generic
freedesktop notification sound.

Reload order is compositor (`hyprctl reload`), Noctalia (`noctalia msg
config-reload`), wallpaper (`noctalia msg wallpaper-set` when the selected file
exists), and Kitty remote `set-colors` only when `KITTY_LISTEN_ON` identifies
a socket. The pinned Noctalia release has a verified
`noctalia msg config-reload` IPC; the renderer uses that command directly and
does not guess a shell process name or restart the session. It does not run
`pw-play`.

## Modes and unsupported surfaces

Game mode remains an overlay: while `modes.game.active` is recorded, rendering
keeps the selected pack but disables its compositor blur/shadow and motion.
When game mode is turned off, the active `theme.json` selection is rendered
again. Focus mode keeps its dim and Do Not Disturb state across a theme reload;
if a theme changes during focus mode, focus-off's saved dim restore point is
updated to the newly selected theme.

The `overview.style`, `overview.rounding`, `overview.gap` and
`overview.dim_inactive` values are validated and carried into the generated
Hyprland file as explicit tokens. The pinned Noctalia/Hyprland configuration
does not expose a verified bento/tiles/pills overview styling interface for
these values, so they are not presented as an active overview implementation.
No second window manager or shell widget is created to imitate one.

The six pack files reserve these original asset paths:

- `assets/wallpapers/themes/<id>.webp`
- `assets/sounds/<id>/notify.ogg` (and an optional `urgent.ogg`)

Those binary assets are not part of this renderer change. Until a selected file
exists, the renderer warns and leaves the current wallpaper/sound link alone;
it does not reuse screenshot artwork or synthesize an uncredited asset. No
notification audio is played by `iarch-theme apply`.

## Editing rules

1. Edit `data/themes/<id>.json`, not generated CSS, Lua, TOML, Kitty or Kvantum
   files.
2. Keep the ID list at exactly the six entries above.
3. Keep values inside the schema and use only Noctalia keys/widgets recorded in
   `data/design/noctalia.json`.
4. Re-render with `python3 tools/render_theme.py` after changing the currently
   selected pack. Apply a different pack with `iarch-theme apply <id>`.
5. Do not change `theme.json` during a renderer-only operation.

For asset licensing and production rules see [THEMES-ASSETS.md](THEMES-ASSETS.md);
for milestone gates see [THEMES-MILESTONES.md](THEMES-MILESTONES.md).

The Dynamic format is **not** documented on this page. A Dynamic pack is a directory
of seven manifests under a schema of its own, not a single `theme.json` like the packs
above; its format, engine, apply pipeline, records and assets policy are in
[THEMES-ARCHITECTURE.md](THEMES-ARCHITECTURE.md),
[THEMES-ASSETS.md](THEMES-ASSETS.md), [THEMES-MILESTONES.md](THEMES-MILESTONES.md)
and the decision records `D-T1-01`…`D-T1-12` in [DECISIONS.md](DECISIONS.md). This
page's own schema (`data/themes/schema.json`) and step list above apply to Classic
only — in particular the "edit the data pack, then re-render" rule, which is how a
Classic preset works and is not how a Dynamic pack is applied.

What is shared: one command. `iarch-theme list --json`
reports Classic and Dynamic groups. `validate`, `import`, `export`, and `preview`
operate on packs, while `apply` snapshots its output, asks the shell and
compositor to reload, and rolls back if either refuses. `rollback` restores the
last successful dynamic apply. The reference pack is a format example, never an
applicable theme. The runtime IPC contract and live compositor integration are
unverified until M1; the shell skeleton cannot acknowledge an apply today.
The settings and cursor projections do not guarantee a live refresh in already
running applications, and wallpaper recipe rendering and sound generation are
scheduled for later milestones.

Dynamic pack validation requires Python `jsonschema`; previews require Pillow.
The installer does not yet provision these dependencies.

Rollback refuses a stale checkpoint or any target edited since the apply, rather
than overwriting newer user changes. Checkpoints made by older unguarded versions
are refused; retain the regular backup files for manual recovery.

### Noctalia legacy icon-colorization warning

Newly generated configurations omit the obsolete global `shell.app_icon_colorize`
setting. Both the older global setting and the newer per-component icon settings
default to false. Existing configurations are not overwritten automatically. To
inspect an existing configuration and then remove the old **false** value:

```sh
iarch-shell fix-legacy-icons
iarch-shell fix-legacy-icons --write
noctalia config validate
```

The write creates a backup in the iArch state backup directory and preserves
other settings. Reload or restart Noctalia if the warning remains. If the legacy
value is true, the command refuses to change it: migrate the desired icon colors
using your Noctalia version's per-component settings instead. You can also supply
an absolute path with `--config`; the default honors `XDG_CONFIG_HOME`.
