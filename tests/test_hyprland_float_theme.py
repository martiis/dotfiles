import os
from pathlib import Path
import subprocess
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / 'desktop/hyprland/session/.local/bin/dotfiles-float-tui'


class FloatThemeTest(unittest.TestCase):
    def test_float_terminal_uses_theme_launcher(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            bin_dir = root / '.local/bin'
            bin_dir.mkdir(parents=True)
            launcher = bin_dir / 'dotfiles-alacritty'
            launcher.write_text('#!/bin/sh\nprintf "%s\\n" "$@" > "$ARGS"\n')
            launcher.chmod(0o755)
            for name, body in {'hyprctl': 'printf "[]"', 'jq': 'echo "100 100"', 'alacritty': 'exit 0'}.items():
                path = bin_dir / name
                path.write_text(f'#!/bin/sh\n{body}\n')
                path.chmod(0o755)
            env = dict(os.environ, HOME=str(root), XDG_RUNTIME_DIR=str(root),
                       PATH=f'{bin_dir}:/usr/bin:/bin', ARGS=str(root / 'args'))
            subprocess.run([str(SCRIPT), 'dotfiles-wifi', 'Wi-Fi', 'echo', 'hello'],
                           env=env, check=True, capture_output=True)
            self.assertTrue((root / 'args').exists(), 'the theme launcher was not called')
            self.assertEqual(['--class', 'dotfiles-wifi', '--title', 'Wi-Fi', '-o',
                              'window.opacity=1.0', 'window.padding.x=0',
                              'window.padding.y=0', '-e', 'echo', 'hello'],
                             (root / 'args').read_text().splitlines())
