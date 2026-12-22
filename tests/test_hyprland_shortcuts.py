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
    def run_guide(self, binds='[]', monitors='[]', status=0, monitor_status=0, json_mode=True):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            shutil.copy(SCRIPT, root / 'dotfiles-shortcuts')
            (root / 'hyprctl').write_text('#!/bin/sh\nprintf "%s\\n" "$*" >> "$CALLS"\nif [ "$2" = binds ]; then printf "%s" "$BINDS"; exit "$STATUS"; fi\nprintf "%s" "$MONITORS"; exit "$MONITOR_STATUS"\n')
            (root / 'hyprctl').chmod(0o755)
            (root / 'qs').write_text('#!/bin/sh\nprintf "%s\\n" "$@" > "$ARGS"\n')
            (root / 'qs').chmod(0o755)
            env = dict(os.environ, PATH=f'{root}:/usr/bin:/bin', BINDS=binds, STATUS=str(status),
                       MONITORS=monitors, MONITOR_STATUS=str(monitor_status),
                       ARGS=str(root / 'args'), CALLS=str(root / 'calls'))
            result = subprocess.run([str(root / 'dotfiles-shortcuts')] + (['--json'] if json_mode else []),
                                    env=env, check=True, capture_output=True, text=True)
            return result.stdout, (root / 'args').read_text() if (root / 'args').exists() else '', (root / 'calls').read_text() if (root / 'calls').exists() else ''

    def test_descriptions_and_chords_are_read_only(self):
        output, _, calls = self.run_guide(json.dumps([
            {'modmask': 65, 'key': 'RETURN', 'description': 'Open terminal\nnow', 'arg': 'danger', 'dispatcher': 'exec'},
            {'modmask': 0, 'key': 'XF86AudioMute', 'description': 'Mute audio'},
            {'modmask': 0, 'key': 'X', 'description': ''},
        ]), json.dumps([{'name': 'DP-1', 'focused': True}]))
        data = json.loads(output)
        self.assertEqual(data['monitor'], 'DP-1')
        self.assertEqual(data['shortcuts'][0], {'chord': 'Super + Shift + Return', 'description': 'Open terminal now', 'category': 'Apps and tools'})
        self.assertNotIn('danger', output)
        self.assertNotIn('dispatcher', output)
        self.assertEqual('-j binds\n-j monitors\n', calls)

    def test_order_and_symbols(self):
        output, _, _ = self.run_guide(json.dumps([
            {'modmask': 64, 'key': 'W', 'description': 'Close window'},
            {'modmask': 0, 'key': 'PRINT', 'description': 'Screenshot region'},
            {'modmask': 64, 'key': 'grave', 'description': 'Toggle workspace map'},
            {'modmask': 64, 'key': '1', 'description': 'Focus workspace 1'},
            {'modmask': 64, 'key': 'slash', 'description': 'Open shortcut guide'},
            {'modmask': 65, 'key': '1', 'description': 'Move window to workspace 1'},
        ]))
        rows = json.loads(output)['shortcuts']
        self.assertEqual([row['category'] for row in rows], ['Apps and tools', 'Workspaces', 'Workspaces', 'Workspaces', 'Windows', 'System and media'])
        self.assertEqual([row['chord'] for row in rows[:2]], ['Super + /', 'Super + `'])
        self.assertEqual([row['description'] for row in rows[2:4]], ['Focus workspace 1', 'Move window to workspace 1'])

    def test_unavailable_empty_and_monitor_failure(self):
        for binds, status, error in [('', 1, True), ('invalid', 0, True), ('[]', 0, False)]:
            with self.subTest(binds=binds):
                output, _, _ = self.run_guide(binds, status=status)
                data = json.loads(output)
                self.assertEqual(bool(data['error']), error)
                self.assertEqual(data['shortcuts'], [])
        output, _, _ = self.run_guide('[{"modmask":0,"key":"X","description":"Test"}]', monitor_status=1)
        self.assertEqual(len(json.loads(output)['shortcuts']), 1)
        self.assertEqual(json.loads(output)['monitor'], '')

    def test_launches_quickshell(self):
        output, args, calls = self.run_guide(json_mode=False)
        self.assertEqual(output, '')
        self.assertEqual(args, '-c\nshortcut-guide\n--no-duplicate\n')
        self.assertEqual(calls, '')

    def test_waybar_config(self):
        path = ROOT / 'desktop/hyprland/session/.config/waybar/config.jsonc'
        config = json.loads(re.sub(r',\s*([}\]])', r'\1', path.read_text()))
        self.assertIn('privacy', config['modules-right'])
        self.assertEqual({'audio-in', 'screenshare'}, {module['type'] for module in config['privacy']['modules']})
        self.assertEqual('$HOME/.local/bin/dotfiles-shortcuts', config['custom/arch']['on-click'])
        self.assertTrue(config['custom/arch']['tooltip-format'])
