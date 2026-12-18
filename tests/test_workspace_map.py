import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / 'desktop/hyprland/session/.local/bin/dotfiles-workspace-map'


class WorkspaceMapTest(unittest.TestCase):
    def test_workspace_dispatch_uses_encoded_selector(self):
        shell = SCRIPT.parents[2] / '.config/quickshell/workspace-map/shell.qml'
        self.assertIn(
            'Quickshell.execDetached(["hyprctl", "dispatch", "hl.dsp.focus({ workspace = \\"" + escaped + "\\" })"])',
            shell.read_text(),
        )

    def run_map(self, monitors, workspaces, clients):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name, value in [('monitors', monitors), ('workspaces', workspaces), ('clients', clients)]:
                (root / name).write_text(json.dumps(value))
            hyprctl = root / 'hyprctl'
            hyprctl.write_text('#!/bin/sh\ncat "$DATA_DIR/$2"\n')
            hyprctl.chmod(0o755)
            env = dict(os.environ, PATH=f'{root}:/usr/bin:/bin', DATA_DIR=directory)
            return subprocess.run([str(SCRIPT)], capture_output=True, text=True, env=env, check=True)

    def test_workspace_selection_and_clipped_logical_geometry(self):
        monitors = [
            {'id': 0, 'name': 'left', 'focused': False, 'x': -1000, 'y': 0,
             'width': 1000, 'height': 800, 'scale': 1, 'transform': 0,
             'activeWorkspace': {'id': 7}},
            {'id': 1, 'name': 'main', 'focused': True, 'x': 0, 'y': 100,
             'width': 2000, 'height': 1000, 'scale': 2, 'transform': 0,
             'activeWorkspace': {'id': 2}},
        ]
        workspaces = [
            {'id': 2, 'name': '2', 'monitor': 'main'},
            {'id': 7, 'name': 'seven', 'monitor': 'left'},
            {'id': -99, 'name': 'special:scratch', 'monitor': 'main'},
        ]
        clients = [
            {'workspace': {'id': 2}, 'class': 'Terminal', 'address': '0x123', 'at': [-100, 200], 'size': [600, 500]},
            {'workspace': {'id': 7}, 'class': 'Editor', 'address': '0x456', 'at': [-500, 400], 'size': [500, 400]},
            {'workspace': {'id': -99}, 'class': 'Hidden', 'address': '0x789', 'at': [0, 100], 'size': [100, 100]},
        ]
        result = json.loads(self.run_map(monitors, workspaces, clients).stdout)
        self.assertEqual(result, {'monitor': 'main', 'active': 2, 'workspaces': [
            {'id': 1, 'name': '1', 'selector': '1', 'aspect': 2, 'windows': []},
            {'id': 2, 'name': '2', 'selector': '2', 'aspect': 2, 'windows': [
                {'app': 'Terminal', 'address': '0x123', 'x': 0, 'y': 0.2, 'w': 0.5, 'h': 0.8}]},
            {'id': 3, 'name': '3', 'selector': '3', 'aspect': 2, 'windows': []},
            {'id': 4, 'name': '4', 'selector': '4', 'aspect': 2, 'windows': []},
            {'id': 7, 'name': 'seven', 'selector': '7', 'aspect': 1.25, 'windows': [
                {'app': 'Editor', 'address': '0x456', 'x': 0.5, 'y': 0.5, 'w': 0.5, 'h': 0.5}]},
        ]})

    def test_named_workspaces_exclude_special_and_sentinel(self):
        monitors = [{'id': 0, 'name': 'main', 'focused': True, 'x': 0, 'y': 0,
                     'width': 1000, 'height': 800, 'scale': 1, 'transform': 0,
                     'activeWorkspace': {'id': -2}}]
        workspaces = [
            {'id': -2, 'name': 'dev', 'monitor': 'main'},
            {'id': -3, 'name': 'special', 'monitor': 'main'},
            {'id': -4, 'name': 'special:scratch', 'monitor': 'main'},
            {'id': -1, 'name': 'sentinel', 'monitor': 'main'},
            {'id': 7, 'name': 'renamed', 'monitor': 'main'},
        ]
        clients = [{'workspace': {'id': -2}, 'class': 'Editor', 'address': '0x456', 'at': [0, 0], 'size': [500, 400]}]
        result = json.loads(self.run_map(monitors, workspaces, clients).stdout)
        self.assertEqual(result, {'monitor': 'main', 'active': -2, 'workspaces': [
            {'id': -2, 'name': 'dev', 'selector': 'name:dev', 'aspect': 1.25, 'windows': [
                {'app': 'Editor', 'address': '0x456', 'x': 0, 'y': 0, 'w': 0.5, 'h': 0.5}]},
            *[{'id': i, 'name': str(i), 'selector': str(i), 'aspect': 1.25, 'windows': []}
              for i in range(1, 5)],
            {'id': 7, 'name': 'renamed', 'selector': '7', 'aspect': 1.25, 'windows': []},
        ]})

    def test_rotated_monitor_uses_logical_dimensions_and_clips_outside_windows(self):
        monitors = [{'id': 0, 'name': 'portrait', 'focused': True, 'x': -400, 'y': -200,
                     'width': 1600, 'height': 800, 'scale': 2, 'transform': 1,
                     'activeWorkspace': {'id': 1}}]
        workspaces = [{'id': 1, 'name': '1', 'monitor': 'portrait'}]
        clients = [{'workspace': {'id': 1}, 'class': 'App', 'address': '0xabc', 'at': [-200, 400], 'size': [400, 400]},
                   {'workspace': {'id': 1}, 'class': 'Outside', 'address': '0xdef', 'at': [100, 0], 'size': [100, 100]}]
        result = json.loads(self.run_map(monitors, workspaces, clients).stdout)
        self.assertEqual(result['workspaces'][0], {
            'id': 1, 'name': '1', 'selector': '1', 'aspect': 0.5,
            'windows': [{'app': 'App', 'address': '0xabc', 'x': 0.5, 'y': 0.75, 'w': 0.5, 'h': 0.25},
                        {'app': 'Outside', 'address': '0xdef', 'x': 1, 'y': 0.25, 'w': 0, 'h': 0.125}]})


if __name__ == '__main__':
    unittest.main()
