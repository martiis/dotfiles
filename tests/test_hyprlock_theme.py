import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SESSION = ROOT / 'desktop/hyprland/session'
SCRIPT = SESSION / '.local/bin/dotfiles-lock'
CONFIG = SESSION / '.config/hypr/hyprlock.conf'
ROLES = ('bg', 'edge', 'text', 'muted', 'accent', 'brand', 'alert')


class LockThemeTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.config = self.root / 'config space/hypr/hyprlock.conf'
        self.config.parent.mkdir(parents=True)
        self.config.write_text(CONFIG.read_text())
        self.palette = self.root / 'state space/dotfiles-theme/current/palette.css'
        self.palette.parent.mkdir(parents=True)
        self.bin = self.root / 'bin'
        self.bin.mkdir()
        stub = self.bin / 'hyprlock'
        stub.write_text('#!/usr/bin/env python3\nimport json, os, pathlib, sys\n'
                        'args = sys.argv[1:]\n'
                        'config = pathlib.Path(args[1]).read_text() if args else None\n'
                        'pathlib.Path(os.environ["RESULT"]).write_text(json.dumps([args, config]))\n')
        stub.chmod(0o755)
        self.env = {**os.environ, 'HOME': str(self.root),
                    'XDG_CONFIG_HOME': str(self.config.parent.parent),
                    'XDG_STATE_HOME': str(self.palette.parents[2]),
                    'PATH': str(self.bin) + os.pathsep + os.environ['PATH'],
                    'RESULT': str(self.root / 'result')}

    def run_lock(self):
        subprocess.run([str(SCRIPT)], env=self.env, check=True, timeout=5)
        return json.loads((self.root / 'result').read_text())

    def test_palette_is_applied_to_rendered_config(self):
        self.palette.write_text(''.join(f'@define-color bar_{role} #{index:06x};\n'
                                        for index, role in enumerate(ROLES, 1)))
        args, config = self.run_lock()
        self.assertTrue(args, 'expected a generated configuration argument')
        self.assertEqual(args[0], '--config')
        for assignment in ('$base = rgb(000001)', '$surface0 = rgb(000002)',
                           '$text = rgb(000003)', '$textAlpha = 000003',
                           '$mauve = rgb(000005)', '$mauveAlpha = 000005',
                           '$yellow = rgb(000006)', '$red = rgb(000007)'):
            self.assertIn(assignment, config)
        self.assertIn('$wallpaper = $HOME/.config/hypr/wallpapers/observatory-blue-hour.jpg', config)
        self.assertIn('path = $wallpaper', config)
        self.assertIn('Password</span>', config)
        self.assertFalse(Path(args[1]).exists())

    def test_desktop_wallpaper_is_used_only_when_available(self):
        self.palette.write_text(''.join(f'@define-color bar_{role} #123456;\n' for role in ROLES))
        image = self.config.parent / 'wallpapers/Forest Lake.webp'
        image.parent.mkdir()
        image.touch()
        self.palette.with_name('hyprpaper.conf').write_text(f'wallpaper {{\n    path = {image}\n}}\n')
        self.assertIn(f'path = {image}\n', self.run_lock()[1])
        image.unlink()
        self.assertIn('path = $wallpaper', self.run_lock()[1])

    def test_missing_or_invalid_palette_uses_original_config(self):
        for content in (None, '@define-color bar_bg #123456;\n',
                        ''.join(f'@define-color bar_{r} #invalid;\n' for r in ROLES)):
            with self.subTest(content=content):
                if content is not None:
                    self.palette.write_text(content)
                args, config = self.run_lock()
                self.assertEqual(args, [])
                self.assertIsNone(config)
