import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
BIN = ROOT / 'desktop/hyprland/session/.local/bin'


class TerminalToolThemesTest(unittest.TestCase):
    def test_btop_uses_isolated_config_when_terminal_overlay_exists(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            stub = root / 'btop'
            stub.write_text('#!/usr/bin/env python3\nimport json, sys\nfrom pathlib import Path\n'
                            'p = Path(sys.argv[2]) if sys.argv[1:2] == ["--config"] else None\n'
                            'print(json.dumps([sys.argv[1:], p.read_text() if p else ""]))\n'
                            'if p: p.write_text(p.read_text() + "update_ms = 3000\\n")\n')
            stub.chmod(0o755)
            config = root / 'config/btop/btop.conf'
            config.parent.mkdir(parents=True)
            original = 'color_theme = "custom"\nupdate_ms = 2000\n'
            config.write_text(original)
            overlay = root / 'state/dotfiles-theme/current/alacritty.toml'
            overlay.parent.mkdir(parents=True)
            overlay.touch()
            env = {**os.environ, 'HOME': temp, 'XDG_CONFIG_HOME': str(root / 'config'),
                   'XDG_STATE_HOME': str(root / 'state'),
                   'PATH': str(root) + os.pathsep + os.environ['PATH']}
            result = subprocess.run([str(BIN / 'dotfiles-btop'), '--preset', '2'],
                                    env=env, text=True, capture_output=True, check=True)
            args, content = json.loads(result.stdout)
            self.assertEqual(args[0], '--config')
            self.assertEqual(args[2:], ['--preset', '2'])
            self.assertIn('color_theme = "TTY"', content)
            self.assertIn('update_ms = 2000', content)
            self.assertEqual(config.read_text(), original)
            self.assertFalse(Path(args[1]).exists())
            self.assertFalse(Path(args[1]).parent.exists())
            self.assertEqual(result.stderr, '')

    def test_btop_forwards_arguments_without_overlay_or_with_explicit_config(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            stub = root / 'btop'
            stub.write_text('#!/bin/sh\nprintf "%s\\n" "$@"\n')
            stub.chmod(0o755)
            env = {**os.environ, 'HOME': temp, 'XDG_STATE_HOME': str(root / 'state'),
                   'PATH': str(root) + os.pathsep + os.environ['PATH']}
            command = [str(BIN / 'dotfiles-btop')]
            result = subprocess.run(command + ['--preset', '2'], env=env, text=True,
                                    capture_output=True, check=True)
            self.assertEqual(result.stdout.splitlines(), ['--preset', '2'])
            overlay = root / 'state/dotfiles-theme/current/alacritty.toml'
            overlay.parent.mkdir(parents=True)
            overlay.touch()
            result = subprocess.run(command + ['--config', 'custom.conf'], env=env, text=True,
                                    capture_output=True, check=True)
            self.assertEqual(result.stdout.splitlines(), ['--config', 'custom.conf'])

    def test_btop_uses_default_config_when_user_has_none(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            stub = root / 'btop'
            stub.write_text('#!/bin/sh\nif [ "$1" = --default-config ]; then\n'
                            '  printf "color_theme = \"Default\"\\nupdate_ms = 2000\\n"\n'
                            'else\n  cat "$2"\nfi\n')
            stub.chmod(0o755)
            overlay = root / 'state/dotfiles-theme/current/alacritty.toml'
            overlay.parent.mkdir(parents=True)
            overlay.touch()
            env = {**os.environ, 'HOME': temp, 'XDG_CONFIG_HOME': str(root / 'config'),
                   'XDG_STATE_HOME': str(root / 'state'),
                   'PATH': str(root) + os.pathsep + os.environ['PATH']}
            result = subprocess.run([str(BIN / 'dotfiles-btop')], env=env, text=True,
                                    capture_output=True, check=True)
            self.assertIn('color_theme = "TTY"', result.stdout)
            self.assertIn('update_ms = 2000', result.stdout)

    def test_btop_forwards_sigint_and_cleans_session(self):
        import signal

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            stub = root / 'btop'
            stub.write_text('#!/usr/bin/env python3\nimport signal, sys\n'
                            'signal.signal(signal.SIGINT, signal.SIG_DFL)\n'
                            'print(sys.argv[2], flush=True)\n'
                            'signal.pause()\n')
            stub.chmod(0o755)
            config = root / 'config/btop/btop.conf'
            config.parent.mkdir(parents=True)
            config.write_text('color_theme = "custom"\n')
            overlay = root / 'state/dotfiles-theme/current/alacritty.toml'
            overlay.parent.mkdir(parents=True)
            overlay.touch()
            env = {**os.environ, 'HOME': temp, 'XDG_CONFIG_HOME': str(root / 'config'),
                   'XDG_STATE_HOME': str(root / 'state'),
                   'PATH': str(root) + os.pathsep + os.environ['PATH']}
            process = subprocess.Popen([str(BIN / 'dotfiles-btop')], env=env,
                                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            path = Path(process.stdout.readline().strip())
            process.send_signal(signal.SIGINT)
            _, stderr = process.communicate(timeout=5)
            self.assertEqual(process.returncode, -signal.SIGINT)
            self.assertEqual(stderr, '')
            self.assertFalse(path.parent.exists())
            self.assertTrue(config.exists())

    def test_missing_btop_exits_without_creating_a_session(self):
        import sys

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            overlay = root / 'state/dotfiles-theme/current/alacritty.toml'
            overlay.parent.mkdir(parents=True)
            overlay.touch()
            env = {**os.environ, 'HOME': temp, 'XDG_STATE_HOME': str(root / 'state'),
                   'PATH': temp}
            result = subprocess.run([sys.executable, str(BIN / 'dotfiles-btop')], env=env,
                                    text=True, capture_output=True)
            self.assertEqual(result.returncode, 127)
            self.assertIn('btop not found', result.stderr)
            self.assertFalse((root / 'state/dotfiles-theme/btop-sessions').exists())

    def test_btop_forwards_exit_status_and_cleans_session(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            stub = root / 'btop'
            stub.write_text('#!/bin/sh\nprintf "%s\\n" "$2"\nexit 23\n')
            stub.chmod(0o755)
            config = root / 'config/btop/btop.conf'
            config.parent.mkdir(parents=True)
            config.write_text('color_theme = "custom"\n')
            overlay = root / 'state/dotfiles-theme/current/alacritty.toml'
            overlay.parent.mkdir(parents=True)
            overlay.touch()
            env = {**os.environ, 'HOME': temp, 'XDG_CONFIG_HOME': str(root / 'config'),
                   'XDG_STATE_HOME': str(root / 'state'),
                   'PATH': str(root) + os.pathsep + os.environ['PATH']}
            result = subprocess.run([str(BIN / 'dotfiles-btop')], env=env,
                                    text=True, capture_output=True)
            self.assertEqual(result.returncode, 23)
            self.assertFalse(Path(result.stdout.strip()).parent.exists())
            self.assertTrue(config.exists())
