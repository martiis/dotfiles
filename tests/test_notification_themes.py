import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SESSION = ROOT / 'desktop/hyprland/session'


class NotificationThemesTest(unittest.TestCase):
    def test_launchers_use_stable_styles_with_current_palette(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            bin_dir = root / 'bin'
            bin_dir.mkdir()
            wrapper = bin_dir / 'dotfiles-notification-panel'
            shutil.copy(SESSION / '.local/bin/dotfiles-notification-panel', wrapper)
            helper = bin_dir / 'dotfiles-theme'
            helper.write_text('#!/bin/sh\nmkdir -p "$XDG_STATE_HOME/dotfiles-theme/current"\nprintf "@define-color bar_bg #123456;\\n" > "$XDG_STATE_HOME/dotfiles-theme/current/palette.css"\n')
            helper.chmod(0o755)
            for app in ('swaync', 'swayosd-server'):
                stub = bin_dir / app
                stub.write_text('#!/bin/sh\nprintf "%s\\n" "$@"\n')
                stub.chmod(0o755)
            env = {**os.environ, 'HOME': str(root), 'XDG_STATE_HOME': str(root / 'state'),
                   'XDG_CONFIG_HOME': str(root / 'config with space'), 'PATH': str(bin_dir) + os.pathsep + os.environ['PATH']}
            state = root / 'state/dotfiles-theme'
            state.mkdir(parents=True)
            for app, config in (('swaync', 'swaync'), ('swayosd-server', 'swayosd')):
                existing = state / (config + '-panel.css')
                existing.write_text('old stylesheet')
                old_file = existing.open()
                self.addCleanup(old_file.close)
                result = subprocess.run([str(wrapper), app, '--example', 'value'], env=env, text=True, capture_output=True, check=True)
                args = result.stdout.splitlines()
                self.assertEqual(args[0], '--style')
                self.assertEqual(args[2:], ['--example', 'value'])
                style = Path(args[1])
                self.assertEqual(style.parent, root / 'state/dotfiles-theme')
                self.assertEqual(old_file.read(), 'old stylesheet')
                css = style.read_text()
                self.assertIn((root / 'config with space' / config / 'style.css').as_uri(), css)
                self.assertIn((root / 'state/dotfiles-theme/current/palette.css').as_uri(), css)
                self.assertLess(css.index('/style.css'), css.index('/palette.css'))

    def test_launchers_fall_back_when_preparation_fails(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            bin_dir = root / 'bin'
            bin_dir.mkdir()
            wrapper = bin_dir / 'dotfiles-notification-panel'
            shutil.copy(SESSION / '.local/bin/dotfiles-notification-panel', wrapper)
            helper = bin_dir / 'dotfiles-theme'
            for app in ('swaync', 'swayosd-server'):
                stub = bin_dir / app
                stub.write_text('#!/bin/sh\nprintf "%s\\n" "$@"\n')
                stub.chmod(0o755)
            env = {**os.environ, 'HOME': str(root), 'XDG_STATE_HOME': str(root / 'state'),
                   'XDG_CONFIG_HOME': str(root / 'config'), 'PATH': str(bin_dir) + os.pathsep + os.environ['PATH']}
            for failure in ('initializer', 'missing helper', 'write'):
                if failure == 'initializer':
                    helper.write_text('#!/bin/sh\nexit 1\n')
                    helper.chmod(0o755)
                elif failure == 'missing helper':
                    helper.unlink()
                else:
                    helper.write_text('#!/bin/sh\nexit 0\n')
                    helper.chmod(0o755)
                for app in ('swaync', 'swayosd-server'):
                    with self.subTest(failure=failure, app=app):
                        result = subprocess.run([str(wrapper), app, '--example', 'value'], env=env,
                                                text=True, capture_output=True, check=True)
                        self.assertEqual(result.stdout.splitlines(), ['--example', 'value'])

    def test_missing_service_is_not_masked(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            wrapper = root / 'dotfiles-notification-panel'
            shutil.copy(SESSION / '.local/bin/dotfiles-notification-panel', wrapper)
            env = {**os.environ, 'HOME': str(root), 'PATH': str(root)}
            for app in ('swaync', 'swayosd-server'):
                with self.subTest(app=app):
                    result = subprocess.run([sys.executable, str(wrapper), app], env=env,
                                            text=True, capture_output=True)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn('FileNotFoundError', result.stderr)
                    self.assertIn("os.execvp(app, [app, *sys.argv[2:]])", result.stderr)

    def test_styles_have_standalone_role_defaults(self):
        for app in ('swaync', 'swayosd'):
            css = (SESSION / '.config' / app / 'style.css').read_text()
            for role in ('bg', 'edge', 'text', 'muted', 'accent', 'brand', 'alert'):
                self.assertIn('@define-color bar_' + role, css)
            self.assertNotIn('../waybar/mocha.css', css)


if __name__ == '__main__':
    unittest.main()
