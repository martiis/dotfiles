import importlib.util
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
BIN = ROOT / 'desktop/hyprland/session/.local/bin'
CONFIG = ROOT / 'stow/tmux/.tmux.conf'
SPEC = importlib.util.spec_from_file_location('app_themes_order', BIN / 'dotfiles_app_themes.py')


class TmuxPaletteOrderTest(unittest.TestCase):
    def test_startup_and_reload_use_selected_palette(self):
        module = importlib.util.module_from_spec(SPEC)
        SPEC.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            plugin = root / '.tmux/plugins/tmux'
            plugin.parent.mkdir(parents=True)
            installed = os.environ.get('TMUX_TEST_CATPPUCCIN')
            if installed:
                plugin.symlink_to(installed, target_is_directory=True)
            else:
                plugin.mkdir()
                script = plugin / 'catppuccin.tmux'
                script.write_text('#!/bin/sh\ntmux set -gF mode-style "bg=#{@thm_surface_0},bold"\n')
                script.chmod(0o755)
            state = root / 'state/dotfiles-theme/current'
            state.mkdir(parents=True)
            env = {**os.environ, 'HOME': temp, 'TMUX': '', 'XDG_STATE_HOME': str(root / 'state')}
            cmd = ['tmux', '-S', str(root / 'socket'), '-f', str(CONFIG)]
            palettes = [
                ('latte', {'bg': '#eff1f5', 'edge': '#ccd0da', 'text': '#4c4f69',
                           'muted': '#6c6f85', 'accent': '#8839ef', 'brand': '#7287fd', 'alert': '#d20f39'}),
                ('gruvbox', {'bg': '#282828', 'edge': '#504945', 'text': '#ebdbb2',
                              'muted': '#a89984', 'accent': '#d3869b', 'brand': '#83a598', 'alert': '#fb4934'}),
            ]
            def write(theme, colors):
                with patch.dict(os.environ, {'HOME': temp, 'XDG_CONFIG_HOME': str(root / 'config')}):
                    module.write_app_themes(state, theme, colors, lambda path, text: path.write_text(text))
            def option(name):
                return subprocess.run(cmd + ['show-option', '-gv', name], env=env, check=True,
                                      text=True, capture_output=True).stdout.strip()
            write(*palettes[0])
            subprocess.run(cmd + ['new-session', '-d'], env=env, check=True)
            try:
                for index, (theme, colors) in enumerate(palettes):
                    if index:
                        write(theme, colors)
                        subprocess.run(cmd + ['source-file', str(CONFIG)], env=env, check=True)
                    self.assertIn('bg=' + colors['edge'], option('mode-style'))
                    if installed:
                        self.assertIn('bg=' + colors['bg'], option('popup-style'))
                        self.assertIn(colors['text'], option('@catppuccin_status_application'))
                        self.assertIn(colors['brand'], option('@catppuccin_status_application'))
                        pane = subprocess.run(cmd + ['show-option', '-wgv', 'pane-active-border-style'],
                                              env=env, check=True, text=True, capture_output=True)
                        self.assertEqual(pane.stdout.strip(), 'fg=' + colors['accent'])
                (root / '.tmux.local.conf').write_text(
                    'set -g @thm_surface_0 "#123456"\nset -g status-right "local status"\n'
                )
                subprocess.run(cmd + ['source-file', str(CONFIG)], env=env, check=True)
                self.assertEqual(option('status-right'), 'local status')
                self.assertEqual(option('@thm_surface_0'), '#123456')
            finally:
                subprocess.run(cmd + ['kill-server'], env=env, check=True)
