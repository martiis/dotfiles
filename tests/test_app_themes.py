import importlib.util
import os
import shutil
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

try:
    import tomllib
except ImportError:
    tomllib = None

ROOT = Path(__file__).resolve().parents[1]
BIN = ROOT / 'desktop/hyprland/session/.local/bin'
SPEC = importlib.util.spec_from_file_location('app_themes', BIN / 'dotfiles_app_themes.py')
COLORS = {'bg': '#112233', 'edge': '#223344', 'text': '#ddeeff',
          'muted': '#8899aa', 'accent': '#aabbcc', 'brand': '#bbccdd', 'alert': '#ff0000'}


class AppThemesTest(unittest.TestCase):
    @unittest.skipIf(tomllib is None, "Python 3.11+ is required for TOML validation")
    def test_alacritty_overlay_imports_base_and_uses_palette(self):
        module = importlib.util.module_from_spec(SPEC)
        SPEC.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            config = root / 'config with space'
            with patch.dict(os.environ, {'HOME': temp, 'XDG_CONFIG_HOME': str(config)}):
                module.write_app_themes(root, 'mocha', COLORS,
                                        lambda path, text: path.write_text(text))
            data = tomllib.loads((root / 'alacritty.toml').read_text())
            self.assertEqual(data['general']['import'], [str(config / 'alacritty/alacritty.toml')])
            self.assertEqual(data['colors']['primary']['background'], COLORS['bg'])
            self.assertEqual(data['colors']['primary']['foreground'], COLORS['text'])
            self.assertEqual(data['colors']['cursor']['cursor'], COLORS['accent'])
            for group in ('normal', 'bright'):
                self.assertEqual(set(data['colors'][group]),
                                 {'black', 'red', 'green', 'yellow', 'blue', 'magenta', 'cyan', 'white'})

    @unittest.skipIf(tomllib is None, "Python 3.11+ is required for TOML validation")
    def test_terminal_ansi_palettes_follow_upstream_colors(self):
        module = importlib.util.module_from_spec(SPEC)
        SPEC.loader.exec_module(module)
        expected = {
            'latte': ('#5c5f77', '#d20f39', '#40a02b', '#df8e1d', '#1e66f5', '#ea76cb', '#179299'),
            'frappe': ('#51576d', '#e78284', '#a6d189', '#e5c890', '#8caaee', '#f4b8e4', '#81c8be'),
            'macchiato': ('#494d64', '#ed8796', '#a6da95', '#eed49f', '#8aadf4', '#f5bde6', '#8bd5ca'),
            'mocha': ('#45475a', '#f38ba8', '#a6e3a1', '#f9e2af', '#89b4fa', '#f5c2e7', '#94e2d5'),
        }
        for name in ('gruvbox', 'gruvbox-dark-soft', 'gruvbox-dark-hard'):
            expected[name] = ('#282828', '#cc241d', '#98971a', '#d79921', '#458588', '#b16286', '#689d6a')
        for name in ('gruvbox-light', 'gruvbox-light-soft', 'gruvbox-light-hard'):
            expected[name] = ('#282828', '#cc241d', '#98971a', '#d79921', '#458588', '#b16286', '#689d6a')
        for theme, values in expected.items():
            with self.subTest(theme=theme), tempfile.TemporaryDirectory() as temp:
                root = Path(temp)
                with patch.dict(os.environ, {'HOME': temp, 'XDG_CONFIG_HOME': str(root / 'config')}):
                    module.write_app_themes(root, theme, COLORS, lambda path, text: path.write_text(text))
                colors = tomllib.loads((root / 'alacritty.toml').read_text())['colors']
                normal = colors['normal']
                self.assertEqual(tuple(normal[k] for k in ('black', 'red', 'green', 'yellow', 'blue', 'magenta', 'cyan')), values)
                self.assertEqual(len({normal[k] for k in ('red', 'green', 'yellow')}), 3)
                self.assertNotEqual(colors['bright']['red'], normal['red'])

    @unittest.skipUnless(shutil.which("tmux"), "tmux is required")
    def test_tmux_overlay_sets_palette_on_a_server(self):
        module = importlib.util.module_from_spec(SPEC)
        SPEC.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            with patch.dict(os.environ, {'HOME': temp, 'XDG_CONFIG_HOME': str(root / 'config')}):
                module.write_app_themes(root, 'mocha', COLORS,
                                        lambda path, text: path.write_text(text))
            state = root / 'state/dotfiles-theme/current'
            state.mkdir(parents=True)
            (state / 'tmux.conf').write_text((root / 'tmux.conf').read_text())
            env = {**os.environ, 'HOME': temp, 'TMUX': '', 'XDG_STATE_HOME': str(root / 'state')}
            socket = str(root / 'tmux.sock')
            command = ['tmux', '-S', socket, '-f', '/dev/null']
            subprocess.run(command + ['new-session', '-d'], env=env, check=True)
            try:
                subprocess.run(command + ['source-file', str(ROOT / 'stow/tmux/.tmux.conf')],
                               env=env, check=True)
                result = subprocess.run(command + ['show-option', '-gv', 'pane-active-border-style'],
                                        env=env, capture_output=True, text=True, check=True)
                self.assertEqual(result.stdout.strip(), 'fg=' + COLORS['accent'])
                result = subprocess.run(command + ['show-option', '-gv', '@thm_fg'],
                                        env=env, capture_output=True, text=True, check=True)
                self.assertEqual(result.stdout.strip(), COLORS['text'])
            finally:
                subprocess.run(command + ['kill-server'], env=env, check=True)

    def test_launcher_uses_overlay_if_present_and_forwards_arguments(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            stub = root / 'alacritty'
            stub.write_text('#!/bin/sh\nprintf "%s\\n" "$@"\n')
            stub.chmod(0o755)
            env = {**os.environ, 'HOME': str(root), 'XDG_STATE_HOME': str(root / 'state'),
                   'PATH': str(root) + os.pathsep + os.environ['PATH']}
            command = [str(BIN / 'dotfiles-alacritty'), '--title', 'example']
            result = subprocess.run(command, env=env, text=True, capture_output=True, check=True)
            self.assertEqual(result.stdout.splitlines(), ['--title', 'example'])
            overlay = root / 'state/dotfiles-theme/current/alacritty.toml'
            overlay.parent.mkdir(parents=True)
            overlay.touch()
            result = subprocess.run(command, env=env, text=True, capture_output=True, check=True)
            self.assertEqual(result.stdout.splitlines(), ['--config-file', str(overlay), '--title', 'example'])


if __name__ == '__main__':
    unittest.main()
