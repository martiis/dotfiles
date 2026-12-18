import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
BIN = ROOT / 'desktop/hyprland/session/.local/bin'
sys.path.insert(0, str(BIN))
SPEC = importlib.util.spec_from_file_location('zed_theme', BIN / 'dotfiles_zed_theme.py')
COLORS = {'bg': '#112233', 'edge': '#223344', 'text': '#ddeeff',
          'muted': '#8899aa', 'accent': '#aabbcc', 'brand': '#bbccdd', 'alert': '#ff0000'}


class ZedThemeTest(unittest.TestCase):
    def test_registered_theme_tracks_current_and_preserves_user_files(self):
        module = importlib.util.module_from_spec(SPEC)
        SPEC.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            config = root / 'config'
            zed = config / 'zed'
            zed.mkdir(parents=True)
            state = root / 'state'
            dark = state / 'mocha'
            dark.mkdir(parents=True)
            write = lambda path, text: path.write_text(text)
            with patch.dict(os.environ, {'HOME': temp, 'XDG_CONFIG_HOME': str(config)}):
                module.write_zed_theme(dark, 'mocha', COLORS, write)
                (state / 'current').symlink_to('mocha')
                link = zed / 'themes/dotfiles.json'
                data = json.loads(link.read_text())
                self.assertEqual(data['themes'][0]['name'], 'Dotfiles')
                self.assertEqual(data['themes'][0]['appearance'], 'dark')
                self.assertEqual(data['themes'][0]['style']['editor.background'], COLORS['bg'])
                self.assertEqual(data['themes'][0]['style']['terminal.ansi.red'], '#f38ba8')
                light = state / 'gruvbox-light-hard'
                light.mkdir()
                module.write_zed_theme(light, 'gruvbox-light-hard', {**COLORS, 'bg': '#eeeeee'}, write)
                (state / 'current').unlink()
                (state / 'current').symlink_to(light.name)
                data = json.loads(link.read_text())['themes'][0]
                self.assertEqual(data['appearance'], 'light')
                self.assertEqual(data['style']['editor.background'], '#eeeeee')
                self.assertEqual(data['style']['terminal.ansi.red'], '#cc241d')
                link.unlink()
                link.write_text('user theme')
                module.write_zed_theme(light, 'gruvbox-light-hard', COLORS, write)
                self.assertEqual(link.read_text(), 'user theme')

    def test_no_zed_config_is_created(self):
        module = importlib.util.module_from_spec(SPEC)
        SPEC.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            with patch.dict(os.environ, {'HOME': temp, 'XDG_CONFIG_HOME': str(root / 'config')}):
                module.write_zed_theme(root, 'mocha', COLORS, lambda path, text: path.write_text(text))
            self.assertFalse((root / 'config').exists())
            self.assertFalse((root / 'zed.json').exists())


if __name__ == '__main__':
    unittest.main()
