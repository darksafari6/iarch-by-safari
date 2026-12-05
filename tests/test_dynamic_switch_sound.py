# Copyright (C) 2026 Safari — GPL-3.0-or-later
"""Switch-sound dispatch uses validated pack data and respects overrides."""
import unittest
from pathlib import Path
from unittest import mock

from iarch.cli import theme_pack_cli, theme_records


class SwitchSoundTests(unittest.TestCase):
    def setUp(self):
        self.docs = {'sounds': {'events': {'switch': {'enabled': True, 'volume': 0.3,
                                                       'file': 'sounds/switch.ogg'}}}}

    def test_enabled_sound_uses_argument_list_and_override_volume(self):
        overrides = {'sounds_enabled': True, 'volume': 0.5}
        with mock.patch.object(theme_records, 'read_overrides', return_value=overrides), \
             mock.patch.object(theme_pack_cli.runner, 'run') as run:
            run.return_value.ok = True
            run.return_value.timed_out = False
            theme_pack_cli._play_switch(self.docs, Path('/pack'))
            run.assert_called_once_with(('paplay', '--volume=32768', '/pack/sounds/switch.ogg'), 10.0)

    def test_disabled_sound_and_failed_player(self):
        overrides = {'sounds_enabled': False, 'volume': None}
        with mock.patch.object(theme_records, 'read_overrides', return_value=overrides), \
             mock.patch.object(theme_pack_cli.runner, 'run') as run:
            theme_pack_cli._play_switch(self.docs, Path('/pack'))
            run.assert_not_called()
        overrides['sounds_enabled'] = True
        with mock.patch.object(theme_records, 'read_overrides', return_value=overrides), \
             mock.patch.object(theme_pack_cli.runner, 'run', return_value=None):
            with self.assertRaisesRegex(RuntimeError, 'could not be played'):
                theme_pack_cli._play_switch(self.docs, Path('/pack'))


if __name__ == '__main__':
    unittest.main()
