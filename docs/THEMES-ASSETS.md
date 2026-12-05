# Dynamic themes: assets and legal policy

A dynamic pack is data plus assets. It is never code that runs at install time, and
no part of one is fetched at apply time. This page says where every kind of asset
comes from, what licence it must carry, and what happens to it if the licence
cannot be established. The rules here are enforced, not advisory: the validator in
`iarch/cli/theme_pack_validate.py` refuses a pack that breaks them, so the failure
shows up as `iarch-theme validate <dir>` exiting non-zero rather than as a licence
problem discovered a year later.

The reference pack, `data/themes/dynamic-reference/`, is a format example. It is not
a finished theme, it is not offered for apply, export or preview, and it promises no
screenshot parity.

## The six rules, and where each one is enforced

| Rule | Enforced by |
| --- | --- |
| A pack is a directory of JSON and assets, never a script | `_inventory()` accepts only the seven `*.json` manifests plus `sounds/`, `preview/` and `wallpapers/`; any other file or directory is `unknown file` / `unknown directory` |
| Nothing in a pack is executable or linked | `st_mode & 0o111` is refused, as are symlinks and hard links (`st_nlink != 1`) |
| Every path stays inside the pack | `_safe_string()` refuses `/`, `~`, `\` and `C:` prefixes, any `..` segment, and NUL bytes |
| Every size is bounded | 2 MB per file, 8 MB unpacked per pack, 2 MB per imported archive, 256 members |
| Every colour lives in `palette.json` | a colour literal anywhere else is `colour literal outside palette.json` |
| A credit names a recorded licence | `credits` are ids into `data/licenses.json`; an id that file does not carry is refused |

## Wallpapers

The recipes are data. `data/themes/<id>/wallpapers/<name>.json` names a style
(`mesh`, `aurora`, `radial`, `diagonal`, `plasma`), two to six palette **roles** —
never colour values — a seed, and optional grain and vignette. Roles mean a
wallpaper cannot drift out of the palette when the palette changes.

`iarch/cli/gen_wallpapers.py` renders a recipe to a 3840×2160 WebP under
`assets/wallpapers/generated/`, reusing the same `(style, stops, seed)` triple so the
result is deterministic for a given Pillow and libwebp. The committed file is what
ships; the recipe is the provenance. Renders are held under 600 KB, and every
generated and desktop wallpaper is measured to a mean luminance below 0.14, because
glass panels stop reading as panels over a bright photograph. `gen_wallpapers.py
--check` re-derives both budgets from the files on disk, so a wallpaper that grows or
brightens fails a gate rather than a review.

Two rules follow from this and are worth stating plainly:

- **A screenshot is not a licence.** The anime wallpapers and album artwork visible
  in the reference screenshots are not included, and no recipe recreates them close
  enough to be a derivative.
- **Users add their own wallpaper locally.** Pointing the desktop at a local image
  is not redistribution and needs no permission; committing it to this repository,
  or into a pack, does need one.

## Sounds

Part 1 ships **no sound files**. `assets/sounds/` holds a README and nothing else.
The three event names every pack must declare (`notification`, `volume`, `switch`)
are declared with `enabled: false` in the reference pack, which is exactly why it
validates without any audio present: the validator requires a file only for an event
that is enabled.

That asymmetry is deliberate — it lets the format be complete before the generator
is. When Part 6 adds `gen_sounds.py`, it must synthesise the samples procedurally
(its own oscillators and envelopes, seeded per theme, no sample libraries, no
recordings from a sound pack whose licence does not allow redistribution), write
`assets/sounds/<theme>/<event>.wav`, and a pack then points at its own copies with
`enabled: true`. Playback already exists and is bounded: `iarch/cli/shell_sound.py`
tries `pw-play`, then `paplay`, exactly once each, with a ten-second timeout, no
shell, and a failure that is reported rather than counted as played.

## Fonts

Four typefaces are vendored under `assets/fonts/`, one per role, each as a variable
TTF beside its upstream `OFL.txt`:

| Role | Family | Licence | Recorded as |
| --- | --- | --- | --- |
| `ui` | Inter | SIL OFL 1.1 | `font-ui` |
| `display` | Outfit | SIL OFL 1.1 | `font-display` |
| `mono` | JetBrains Mono | SIL OFL 1.1 | `font-mono-vendored` |
| `rounded` | Nunito | SIL OFL 1.1 | `font-rounded` |

The rule is OFL only, and the licence file travels with the font. A pack's
`theme.json` `fonts` block names **roles**, not families, so no pack can point at a
family this repository has not vendored. The families the *system* may also provide
are a separate question and stay open in `docs/UNVERIFIED.md` (TP-13, TP-18): a name
in a fontconfig preference list costs nothing when it is absent, but an installer
fatal on an unresolvable package name takes the whole install down, so those names
are recorded rather than added to a fatal list.

## Icons

`assets/icons/shell/` carries eight SVGs from Lucide, with the complete upstream
licence in `assets/icons/shell/LICENSE.txt`; that licence identifies which icons
derive from Feather and so carry the additional MIT notice. Recorded as
`shell-icon-assets` (ISC AND MIT).

The desktop icon theme is different: each preset names one (`Papirus-Dark`,
`Papirus-Light`), `iarch-theme` reports it, and it does **not** apply it, because no
runtime mechanism was verified against the toolkit releases in use
(`docs/UNVERIFIED.md` TP-19). Reporting a name that is not in effect is honest;
setting one and claiming it took effect is not.

## Previews

`iarch-theme preview <id>` draws a PNG from the pack's own palette and layout at
800×450, into `$XDG_CACHE_HOME/iarch/theme-previews/<id>.png`, written atomically
through a temporary file and `os.replace`. It is a palette diagram with a carved
header, a token grid and the enabled surface list — every pixel comes from the pack
plus the bundled font, so there is nothing to license.

It says so on its own face: *"Illustrative only; not a live shell screenshot."* A
preview is not evidence of screenshot parity and must not be presented as one. A pack
may carry a committed `preview/<name>.png` for the Settings grid, under the same size
and path limits as everything else.

## Adapting third-party work

Before copying or adapting anything: identify the upstream project, the version, the
source, the author and the licence. Preserve the required notices, comply with the
source and licence obligations, and record local modifications. If the licence or the
rights cannot be established, do not ship the material.

Every component goes into `branding/notices.json`, from which
`THIRD_PARTY_NOTICES.md` and `data/licenses.json` are generated
(`python3 tools/notices.py --write`; `--check` fails when either file has drifted).
An asset whose rights are not yet established carries `TODO(verify)` in its licence
field and a `verify_ids` entry pointing at a row in `docs/UNVERIFIED.md`, and
`tests/test_branding.py` fails if such a component is missing from that file. Jinja2
and MarkupSafe were reclassified as `optional-dependency` on 2026-12-05, because
nothing in this repository needs them: the GTK sheets render through
`tools/template_subset.py` when Jinja2 is absent.
