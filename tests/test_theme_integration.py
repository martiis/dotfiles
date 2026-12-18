import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SESSION = Path(__file__).resolve().parents[1] / 'desktop/hyprland/session'


class ThemeIntegrationTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.config = self.root / 'config'
        self.state = self.root / 'state/dotfiles-theme'
        self.bin = self.root / 'bin'
        self.bin.mkdir()
        for name in ('dotfiles-theme', 'dotfiles_app_themes.py', 'dotfiles_editor_themes.py', 'dotfiles_zed_theme.py'):
            (self.bin / name).symlink_to(SESSION / '.local/bin' / name)
        for name in ('waybar/style.css', 'wofi/style.css', 'hypr/wallpapers/observatory-blue-hour.jpg',
                     'hypr/wallpapers/observatory-gruvbox-dark.jpg'):
            path = self.config / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.touch()
        for theme, color in (('mocha', '123456'), ('gruvbox', 'abcdef')):
            (self.config / 'waybar' / (theme + '.css')).write_text(''.join(
                f'@define-color bar_{role} #{color};\n' for role in
                ('bg', 'edge', 'text', 'muted', 'accent', 'brand', 'alert')))
        self.env = {'HOME': str(self.root / 'home'), 'HERDR_APP_HOME': str(self.root / 'herdr-app'),
                    'XDG_CONFIG_HOME': str(self.config), 'XDG_STATE_HOME': str(self.root / 'state'),
                    'XDG_RUNTIME_DIR': str(self.root / 'runtime'), 'DBUS_SESSION_BUS_ADDRESS': 'unix:path=' + str(self.root / 'no-bus'),
                    'PATH': os.defpath}

    def run_theme(self, *args):
        return subprocess.run([sys.executable, str(self.bin / 'dotfiles-theme'), *args],
                              env=self.env, capture_output=True, text=True, timeout=5)

    def test_zed_theme_follows_switch_via_stow_like_links(self):
        (self.config / 'zed').mkdir()
        for theme, color in (('mocha', '#123456'), ('gruvbox', '#abcdef')):
            result = self.run_theme('set', theme)
            self.assertEqual(result.returncode, 0, result.stderr)
            link = self.config / 'zed/themes/dotfiles.json'
            self.assertTrue(link.is_symlink())
            self.assertEqual(json.loads(link.read_text())['themes'][0]['style']['background'], color)
            self.assertTrue((self.state / 'current/waybar.css').is_file())

    def test_inaccessible_optional_config_does_not_block_waybar(self):
        (self.config / 'zed').mkdir()
        (self.config / 'zed/themes').write_text('not a directory')
        app = self.root / 'herdr-app'
        app.mkdir()
        (app / 'settings.json').write_text('{}')
        (app / 'themes').write_text('not a directory')
        result = self.run_theme('set', 'gruvbox')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(os.readlink(self.state / 'current'), 'gruvbox')
        self.assertTrue((self.state / 'current/waybar.css').is_file())
        self.assertTrue((self.state / 'current/zed.json').is_file())

    def test_optional_artifact_state_failure_prevents_publication(self):
        (self.config / 'zed').mkdir()
        broken = self.state / 'gruvbox/zed.json'
        broken.mkdir(parents=True)
        result = self.run_theme('set', 'gruvbox')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('cannot write theme state', result.stderr)
        self.assertFalse((self.state / 'current').exists())
