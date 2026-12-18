import json
import os
import re
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'desktop/hyprland/session/.local/bin/dotfiles-shortcuts'


class ShortcutsTest(unittest.TestCase):
    def run_guide(self, binds, status=0):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            shutil.copy(SCRIPT, root / 'dotfiles-shortcuts')
            (root / 'dotfiles-theme').write_text('#!/bin/sh\nprintf "%s\\n" "$@" > "$ARGS"\ncat > "$ROWS"\nprintf "selected; touch /tmp/never-dispatch\\n"\n')
            (root / 'dotfiles-theme').chmod(0o755)
            (root / 'hyprctl').write_text('#!/bin/sh\nprintf "%s\\n" "$*" >> "$CALLS"\nprintf "%s" "$BINDS"\nexit "$STATUS"\n')
            (root / 'hyprctl').chmod(0o755)
            env = dict(os.environ, PATH=f'{root}:/usr/bin:/bin', BINDS=binds, STATUS=str(status),
                       ARGS=str(root / 'args'), ROWS=str(root / 'rows'), CALLS=str(root / 'calls'))
            subprocess.run([str(root / 'dotfiles-shortcuts')], env=env, check=True, capture_output=True)
            return (root / 'rows').read_text(), (root / 'args').read_text(), (root / 'calls').read_text()

    def test_descriptions_and_chords_are_read_only(self):
        rows, args, calls = self.run_guide(json.dumps([
            {'modmask': 65, 'key': 'RETURN', 'description': 'Open terminal', 'arg': 'danger'},
            {'modmask': 0, 'key': 'XF86AudioMute', 'description': 'Mute audio'},
            {'modmask': 0, 'key': 'X', 'description': ''},
        ]))
        self.assertIn('Super + Shift + Return', rows)
        self.assertIn('Open terminal', rows)
        self.assertIn('Mute audio', rows)
        self.assertNotIn('danger', rows)
        self.assertIn('wofi\n--dmenu\n', args)
        self.assertEqual('-j binds\n', calls)

    def test_waybar_config(self):
        path = ROOT / 'desktop/hyprland/session/.config/waybar/config.jsonc'
        config = json.loads(re.sub(r',\s*([}\]])', r'\1', path.read_text()))
        self.assertIn('privacy', config['modules-right'])
        self.assertEqual({'audio-in', 'screenshare'},
                         {module['type'] for module in config['privacy']['modules']})
        self.assertEqual('$HOME/.local/bin/dotfiles-shortcuts', config['custom/arch']['on-click'])
        self.assertTrue(config['custom/arch']['tooltip-format'])

    def test_unavailable_or_empty_has_message(self):
        for binds, status in [('', 1), ('[]', 0), ('invalid', 0)]:
            with self.subTest(binds=binds):
                rows, _, calls = self.run_guide(binds, status)
                self.assertIn('No shortcuts available', rows)
                self.assertEqual('-j binds\n', calls)
