# Copyright (C) 2026 Safari — GPL-3.0-or-later
"""Opt-in preference and Settings plan, without a running desktop."""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'iarch' / 'settings-app'))
from iarch.cli import engine_state, session_guard  # noqa: E402
from iarch_settings.pages import appearance, plan  # noqa: E402
from iarch_settings.services import themes, runner  # noqa: E402


class DynamicOptInTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        self.env = {'HOME': str(root), 'IARCH_CONFIG_DIR': str(root / 'config'),
                    'IARCH_STATE_DIR': str(root / 'state')}

    def test_default_and_explicit_boolean(self):
        self.assertFalse(engine_state.dynamic_engine_enabled(self.env))
        with self.assertRaises(ValueError):
            engine_state.set_dynamic_engine_enabled(1, self.env)
        engine_state.set_dynamic_engine_enabled(True, self.env)
        self.assertTrue(engine_state.dynamic_engine_enabled(self.env))
        engine_state.set_dynamic_engine_enabled(False, self.env)
        self.assertFalse(engine_state.dynamic_engine_enabled(self.env))
        self.assertTrue(list((Path(self.env['IARCH_STATE_DIR']) / 'backups').rglob('*.bak')))

    def test_symlink_refused_and_external_file_untouched(self):
        config = Path(self.env['IARCH_CONFIG_DIR'])
        config.mkdir()
        target = Path(self.tmp.name) / 'external'
        target.write_text('unchanged')
        (config / 'dynamic-engine.json').symlink_to(target)
        with self.assertRaises(ValueError):
            engine_state.set_dynamic_engine_enabled(True, self.env)
        self.assertEqual('unchanged', target.read_text())

    def test_pending_operation_refuses_write(self):
        with mock.patch.object(session_guard, 'assert_ready', side_effect=session_guard.SessionBlocked('recover first')):
            with self.assertRaisesRegex(session_guard.SessionBlocked, 'recover first'):
                engine_state.set_dynamic_engine_enabled(True, self.env)
        self.assertFalse(engine_state.dynamic_engine_enabled(self.env))

    def test_switch_widget_reads_source_and_dispatches_changes(self):
        from iarch_settings import widgets
        context = plan.default_context()
        row = next(r for r in appearance.build(context).walk()
                   if r.action == 'themes.set_dynamic_engine_enabled')
        renderer = widgets.Renderer(context)
        control = mock.MagicMock()
        with mock.patch.dict(os.environ, self.env), \
             mock.patch.object(widgets, 'Adw') as adw, \
             mock.patch.object(renderer, 'ensure'), mock.patch.object(renderer, '_labelled'):
            adw.SwitchRow.return_value = control
            engine_state.set_dynamic_engine_enabled(True, self.env)
            renderer._switch_row(row)
            control.set_active.assert_called_once_with(True)
            callback = control.connect.call_args.args[1]
            control.get_active.return_value = False
            callback(control, None)
            self.assertFalse(engine_state.dynamic_engine_enabled(self.env))

    def test_renderer_reports_refusal_instead_of_claiming_success(self):
        from iarch_settings.widgets import Renderer
        context = plan.default_context()
        page = appearance.build(context)
        row = next(r for r in page.walk() if r.action == 'themes.set_dynamic_engine_enabled')
        renderer = Renderer(context)
        with mock.patch.object(themes, 'set_dynamic_engine_enabled', return_value=runner.Outcome([], runner.FAILED, reason='recover first')):
            self.assertFalse(renderer.write(row, True))
        self.assertIn('recover first', renderer.messages)

    def test_welcome_tour_is_first_run_and_dismissal_never_enables_engine(self):
        from iarch_settings.widgets.window import Window
        context = plan.default_context()
        context.settings['app']['last_page'] = 'appearance'
        window = Window(context=context, env=self.env)
        window.pages = {'home': object(), 'appearance': object()}
        self.assertTrue(themes.welcome_pending(self.env))
        self.assertEqual('home', window.start_page())
        self.assertEqual(runner.OK, themes.complete_welcome(self.env).verdict)
        self.assertFalse(themes.welcome_pending(self.env))
        self.assertEqual('appearance', window.start_page())
        self.assertFalse(engine_state.dynamic_engine_enabled(self.env))
        marker = Path(self.env['IARCH_STATE_DIR']) / 'welcome-complete.json'
        marker.write_text('invalid')
        self.assertTrue(themes.welcome_pending(self.env))

    def test_welcome_tour_refuses_unsafe_marker(self):
        state = Path(self.env['IARCH_STATE_DIR'])
        state.mkdir()
        other = Path(self.tmp.name) / 'other'
        other.write_text('safe')
        (state / 'welcome-complete.json').symlink_to(other)
        self.assertEqual(runner.FAILED, themes.complete_welcome(self.env).verdict)
        self.assertEqual('safe', other.read_text())

    def test_welcome_button_dispatches_completion(self):
        from iarch_settings import widgets
        from iarch_settings.pages import home
        context = plan.default_context()
        row = next(r for r in home.build(context).walk() if r.action == 'themes.complete_welcome')
        renderer = widgets.Renderer(context)
        control = mock.MagicMock()
        with mock.patch.object(widgets, 'Adw') as adw, mock.patch.object(renderer, 'ensure'), \
             mock.patch.object(renderer, '_labelled'), mock.patch.object(themes, 'welcome_pending', return_value=True), \
             mock.patch.object(themes, 'complete_welcome', return_value=runner.Outcome([], runner.OK)) as finish:
            adw.ButtonRow.return_value = control
            renderer._button_row(row)
            callback = control.connect.call_args.args[1]
            callback(control)
            finish.assert_called_once_with()
            control.set_visible.assert_called_once_with(False)

    def test_welcome_card_and_theme_selector_delegate_safely(self):
        from iarch_settings.pages import home
        welcome = home.build(plan.default_context())
        self.assertTrue(any(r.action == 'themes.set_dynamic_engine_enabled' for r in welcome.walk()))
        page = appearance.build(plan.default_context())
        row = next(r for r in page.walk() if r.action == 'themes.apply_session_theme')
        self.assertEqual('themes.session_theme_choices', row.choices_source)
        choices = themes.session_theme_choices()
        self.assertEqual('select', choices[0][0])
        self.assertTrue(any(label.startswith('Classic — ') for _, label in choices))
        self.assertFalse(any('planned' in label.lower() for _, label in choices))
        with mock.patch.object(themes.runner, 'python_tool') as run:
            self.assertEqual(runner.FAILED, themes.apply_session_theme('../invalid').verdict)
            run.assert_not_called()
            themes.apply_session_theme(choices[1][0])
            self.assertEqual(['apply', choices[1][0]], run.call_args.args[1])

    def test_theme_selector_dispatches_selected_pack(self):
        from iarch_settings import widgets
        context = plan.default_context()
        row = next(r for r in appearance.build(context).walk() if r.action == 'themes.apply_session_theme')
        renderer = widgets.Renderer(context)
        control = mock.MagicMock()
        with mock.patch.object(widgets, 'Adw') as adw, mock.patch.object(widgets, 'Gtk') as gtk, \
             mock.patch.object(renderer, 'ensure'), mock.patch.object(renderer, '_labelled'), \
             mock.patch.object(themes, 'apply_session_theme', return_value=runner.Outcome([], runner.OK)) as apply:
            adw.ComboRow.return_value = control
            renderer._combo_row(row)
            callback = control.connect.call_args.args[1]
            control.get_selected.return_value = 1
            callback(control, None)
            apply.assert_called_once_with(themes.session_theme_choices()[1][0])
            control.set_selected.assert_called_with(0)

    def test_settings_row_uses_same_preference_and_no_switch(self):
        page = appearance.build(plan.default_context())
        row = next(r for r in page.walk() if r.action == 'themes.set_dynamic_engine_enabled')
        self.assertEqual('themes.dynamic_engine_enabled', row.source)
        with mock.patch.dict(os.environ, self.env), mock.patch('iarch.cli.shell_switch.verified_switch') as switch:
            self.assertFalse(themes.dynamic_engine_enabled())
            self.assertEqual(runner.OK, themes.set_dynamic_engine_enabled(True).verdict)
            self.assertTrue(themes.dynamic_engine_enabled())
            switch.assert_not_called()


if __name__ == '__main__':
    unittest.main()
