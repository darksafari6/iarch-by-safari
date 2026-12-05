# Copyright (C) 2026 Safari — GPL-3.0-or-later
"""The stdlib template renderer must agree with Jinja2, byte for byte.

Purpose
    ``tools/template_subset.py`` exists so that a host without Jinja2 can still run
    ``iarch-theme apply``. That is only safe if the fallback produces exactly what
    Jinja2 produces: a sheet that differs by one newline would fail the drift check
    in CI, and a sheet that differs by one declaration would ship a different
    design on the machines that lack the optional dependency.

Inputs
    Every shipped template in ``iarch/lib/templates`` and every context the GTK
    renderer can build: two GTK versions x six presets x four intensities x
    reduce-motion on and off.

Outputs
    One test per template for the exhaustive equality, plus the guard tests that
    keep the subset honest: a construct outside the subset is refused, a missing
    context key is an error rather than an empty string, and the templates contain
    no tag outside what the subset documents.
"""
from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import template_subset as subset  # noqa: E402
from iarch.cli import render_gtk_css as gtk  # noqa: E402

TOKENS = gtk.load_tokens()
SURFACE = gtk.load_surface()
PRESETS = sorted(p.stem for p in gtk.PRESET_DIR.glob("*.json"))


def has_jinja() -> bool:
    return importlib.util.find_spec("jinja2") is not None


class EqualityWithJinja(unittest.TestCase):
    """The whole reason the fallback is safe: identical output, every context."""

    def test_every_preset_intensity_and_motion_setting_renders_identically(self):
        if not has_jinja():
            self.skipTest("Jinja2 is not installed, so there is nothing to compare against")
        cases = 0
        for version in gtk.VERSIONS:
            for preset_id in PRESETS:
                preset = gtk.load_preset(preset_id)
                for intensity in TOKENS["intensities"]:
                    for reduce_motion in (False, True):
                        with self.subTest(gtk=version, preset=preset_id,
                                          intensity=intensity, reduce_motion=reduce_motion):
                            context = gtk.build_context(TOKENS, preset, SURFACE, intensity,
                                                        version, reduce_motion=reduce_motion)
                            path = subset.TEMPLATE_DIR / f"gtk{version}.css.j2"
                            expected = gtk._render_with_jinja(path, context).rstrip("\n")
                            actual = subset.render(path.read_text(encoding="utf-8"), context, path).rstrip("\n")
                            self.assertEqual(expected, actual)
                            cases += 1
        self.assertEqual(2 * len(PRESETS) * len(TOKENS["intensities"]) * 2, cases)

    def test_the_shipped_payload_round_trips_through_the_fallback(self):
        """The committed .config sheets are what the subset renders, byte for byte.

        ``render_gtk_css --check --repo`` proves the Jinja2 path reproduces the
        payload; this proves the no-Jinja2 path reproduces the same file, so a host
        without Jinja2 does not see the shipped sheets as drift on its first check.
        """
        preset = gtk.load_preset("midnight-glass")
        intensity = gtk.resolve_intensity(TOKENS, preset, None)
        for version in gtk.VERSIONS:
            with self.subTest(gtk=version):
                path = gtk.REPO_CONFIG / f"gtk-{version}.0" / "gtk.css"
                context = gtk.build_context(TOKENS, preset, SURFACE, intensity, version)
                name = f"gtk{version}.css.j2"
                body = subset.render((subset.TEMPLATE_DIR / name).read_text(encoding="utf-8"),
                                     context, subset.TEMPLATE_DIR / name)
                self.assertEqual(path.read_text(encoding="utf-8"),
                                 gtk.rendered_text(path, body.rstrip("\n")))


class TheSubsetIsRefusedNotGuessed(unittest.TestCase):

    def render(self, text, context=None):
        return subset.render(text, context or {"a": {"b": 1}}, None)

    def test_a_filter_is_refused(self):
        with self.assertRaises(subset.TemplateError) as caught:
            self.render("{{ a.b | upper }}")
        self.assertIn("filter", str(caught.exception))

    def test_a_for_loop_is_refused_by_name(self):
        with self.assertRaises(subset.TemplateError) as caught:
            self.render("{% for x in a %}x{% endfor %}")
        self.assertIn("outside the Jinja2 subset", str(caught.exception))

    def test_an_else_is_refused_rather_than_ignored(self):
        with self.assertRaises(subset.TemplateError) as caught:
            self.render("{% if a.b %}yes{% else %}no{% endif %}")
        self.assertIn("no else/elif", str(caught.exception))

    def test_an_include_is_refused(self):
        with self.assertRaises(subset.TemplateError):
            self.render("{% include 'x.j2' %}")

    def test_a_missing_context_key_is_an_error_not_an_empty_string(self):
        with self.assertRaises(subset.TemplateError) as caught:
            self.render("{{ a.missing }}")
        self.assertIn("missing 'missing'", str(caught.exception))

    def test_a_boolean_in_text_is_refused(self):
        with self.assertRaises(subset.TemplateError):
            self.render("{{ a.b }}", {"a": {"b": True}})

    def test_an_unclosed_macro_is_an_error(self):
        with self.assertRaises(subset.TemplateError):
            self.render("{% macro m(x) %}{{ x }}")

    def test_the_error_names_the_line(self):
        with self.assertRaises(subset.TemplateError) as caught:
            self.render("line one\nline two\n{{ a.nope }}\n")
        self.assertEqual(3, caught.exception.line)


class TheSubsetCoversTheShippedTemplates(unittest.TestCase):

    def test_the_dialect_is_what_the_templates_use(self):
        """Every tag in every shipped template parses. A new one shows up here first."""
        allowed_statements = ("macro", "endmacro", "if", "endif", "set")
        preset = gtk.load_preset("midnight-glass")
        names = subset.subset_template_names()
        self.assertEqual(["gtk3.css.j2", "gtk4.css.j2"], names)
        for name in names:
            version = name[len("gtk"):-len(".css.j2")]
            text = (subset.TEMPLATE_DIR / name).read_text(encoding="utf-8")
            with self.subTest(template=name):
                for kind, value, line in subset.tokenize(text):
                    if kind != "stmt":
                        continue
                    self.assertIn(value.split(None, 1)[0], allowed_statements,
                                  f"{name}:{line} uses an unlisted statement: {value!r}")
                # And it renders against the context the renderer really builds.
                context = gtk.build_context(TOKENS, preset, SURFACE, "frosted", version)
                self.assertTrue(subset.render(text, context, subset.TEMPLATE_DIR / name).strip())

    def test_whitespace_control_matches_jinja_for_each_form(self):
        cases = [
            ("a\n  {%- if a.b %}\nX\n  {%- endif %}\n", "a\nX\n"),
            ("a  {{- a.b -}}  b", "a1b"),
            ("{#- a comment -#}\nb", "b"),
            ("{% macro m(x) -%}\n{{ x }}\n{%- endmacro %}{{ m(a.b) }}", "1"),
            ("{% macro m(x) %}{{ x }}{% endmacro %}m({{ a.b }})", "m(1)"),
        ]
        for template, expected in cases:
            with self.subTest(template=template):
                self.assertEqual(expected, subset.render(template, {"a": {"b": 1}}))


if __name__ == "__main__":
    unittest.main()
