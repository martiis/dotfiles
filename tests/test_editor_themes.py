import json
import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

try:
    import tomllib
except ImportError:
    tomllib = None
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
BIN = ROOT / 'desktop/hyprland/session/.local/bin'
sys.path.insert(0, str(BIN))
SPEC = importlib.util.spec_from_file_location('editor_themes', BIN / 'dotfiles_editor_themes.py')
COLORS = {'bg': '#112233', 'edge': '#223344', 'text': '#ddeeff',
          'muted': '#8899aa', 'accent': '#aabbcc', 'brand': '#bbccdd', 'alert': '#ff0000'}


class EditorThemesTest(unittest.TestCase):
    @unittest.skipIf(tomllib is None, "Python 3.11+ is required for TOML validation")
    def test_herdr_tui_preserves_config_and_applies_palette(self):
        module = importlib.util.module_from_spec(SPEC)
        SPEC.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            config = root / 'config/herdr/config.toml'
            config.parent.mkdir(parents=True)
            config.write_text((ROOT / 'stow/herdr-tui/.config/herdr/config.toml').read_text())
            with patch.dict(os.environ, {'HOME': temp, 'XDG_CONFIG_HOME': str(root / 'config'),
                                         'HERDR_APP_HOME': str(root / 'absent-app')}):
                module.write_editor_themes(root, 'mocha', COLORS,
                                           lambda path, text: path.write_text(text))
            original = tomllib.loads(config.read_text())
            result = tomllib.loads((root / 'herdr.toml').read_text())
            self.assertEqual(result['keys'], original['keys'])
            self.assertEqual(result['ui'], original['ui'])
            self.assertEqual(result['theme']['custom']['panel_bg'], 'reset')
            self.assertEqual(result['theme']['custom']['sidebar_bg'], COLORS['bg'])
            self.assertEqual(result['theme']['custom']['accent'], COLORS['accent'])

    def test_herdr_app_palette_uses_one_home_and_respects_existing_theme(self):
        module = importlib.util.module_from_spec(SPEC)
        SPEC.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            home = root / 'app'
            home.mkdir()
            (home / 'settings.json').write_text('{"theme":"gruvbox"}')
            state = root / 'state'
            state.mkdir()
            dark = state / 'dark'
            dark.mkdir()
            with patch.dict(os.environ, {'HOME': temp, 'HERDR_APP_HOME': str(home), 'XDG_CONFIG_HOME': str(root / 'config')}):
                module.write_editor_themes(dark, 'gruvbox', COLORS, lambda path, text: path.write_text(text))
                (state / 'current').symlink_to('dark')
                link = home / 'themes/dotfiles.json'
                self.assertEqual(json.loads(link.read_text())['background'], COLORS['bg'])
                self.assertEqual(json.loads(link.read_text())['ansi'][4], '#458588')
                light = state / 'light'
                light.mkdir()
                colors = {**COLORS, 'bg': '#eeeeee'}
                module.write_editor_themes(light, 'gruvbox-light', colors, lambda path, text: path.write_text(text))
                (state / 'current').unlink()
                (state / 'current').symlink_to('light')
                self.assertEqual(json.loads(link.read_text())['background'], '#eeeeee')
                link.unlink()
                link.write_text('user theme')
                module.write_editor_themes(light, 'gruvbox-light', colors, lambda path, text: path.write_text(text))
                self.assertEqual(link.read_text(), 'user theme')

    def test_malformed_optional_settings_do_not_break_generation(self):
        module = importlib.util.module_from_spec(SPEC)
        SPEC.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            home = root / 'app'
            home.mkdir()
            settings = home / 'settings.json'
            for contents in ('{', '[]', 'null'):
                settings.write_text(contents)
                with patch.dict(os.environ, {'HOME': temp, 'HERDR_APP_HOME': str(home), 'XDG_CONFIG_HOME': str(root / 'config')}):
                    module.write_editor_themes(root, 'mocha', COLORS, lambda path, text: path.write_text(text))
                self.assertEqual(settings.read_text(), contents)

    def test_app_theme_directory_symlink_is_not_modified(self):
        module = importlib.util.module_from_spec(SPEC)
        SPEC.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            home = root / 'app'
            home.mkdir()
            (home / 'settings.json').write_text('{}')
            target = root / 'private'
            target.mkdir()
            (home / 'themes').symlink_to(target, target_is_directory=True)
            with patch.dict(os.environ, {'HOME': temp, 'HERDR_APP_HOME': str(home), 'XDG_CONFIG_HOME': str(root / 'config')}):
                module.write_editor_themes(root, 'mocha', COLORS, lambda path, text: path.write_text(text))
            self.assertEqual(list(target.iterdir()), [])

    def test_zed_uses_system_gruvbox_pair(self):
        settings = json.loads((ROOT / 'stow/zed/.config/zed/settings.json').read_text())
        self.assertEqual(settings['theme'], {'mode': 'system', 'light': 'Gruvbox Light', 'dark': 'Gruvbox Dark'})

    def test_herdr_launcher_uses_generated_config_only_when_present(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            stub = root / 'herdr'
            stub.write_text('#!/bin/sh\nprintf "%s\\n" "${HERDR_CONFIG_PATH-unset}" "$@"\n')
            stub.chmod(0o755)
            env = {**os.environ, 'HOME': str(root), 'XDG_STATE_HOME': str(root / 'state'),
                   'PATH': str(root) + os.pathsep + os.environ['PATH']}
            env.pop('HERDR_CONFIG_PATH', None)
            command = [str(BIN / 'dotfiles-herdr'), '--session', 'work']
            result = subprocess.run(command, env=env, text=True, capture_output=True, check=True)
            self.assertEqual(result.stdout.splitlines(), ['unset', '--session', 'work'])
            overlay = root / 'state/dotfiles-theme/current/herdr.toml'
            overlay.parent.mkdir(parents=True)
            overlay.touch()
            result = subprocess.run(command, env=env, text=True, capture_output=True, check=True)
            self.assertEqual(result.stdout.splitlines(), [str(overlay), '--session', 'work'])


if __name__ == '__main__':
    unittest.main()
