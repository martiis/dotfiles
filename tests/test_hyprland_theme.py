import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / 'desktop/hyprland/session/.local/bin/dotfiles-theme'


class ThemeTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.env = {**os.environ, 'HOME': str(self.root), 'XDG_RUNTIME_DIR': str(self.root),
                    'XDG_CONFIG_HOME': str(self.root / 'config'),
                    'XDG_STATE_HOME': str(self.root / 'state')}
        self.env.pop('HYPRLAND_INSTANCE_SIGNATURE', None)
        for name in ('waybar/style.css', 'waybar/mocha.css', 'waybar/gruvbox.css',
                     'wofi/style.css', 'hypr/wallpapers/japan-alley.png',
                     'hypr/wallpapers/cool.jpg'):
            path = self.root / 'config' / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.touch()
        self.bin = self.root / 'bin'
        self.bin.mkdir()
        self.env['PATH'] = str(self.bin) + os.pathsep + self.env['PATH']
        self.env['CALLS'] = str(self.root / 'calls')

    def mock_command(self, name, body):
        path = self.bin / name
        path.write_text('#!/usr/bin/env python3\nimport os, sys\n' + body)
        path.chmod(0o755)

    def calls(self):
        return (self.root / 'calls').read_text().splitlines()

    def run_theme(self, *args):
        return subprocess.run([sys.executable, str(SCRIPT), *args], env=self.env,
                              capture_output=True, text=True, timeout=5)

    def test_open_wofi_type_rejects_repeated_launches_but_can_reopen(self):
        for command in (('wofi', '--dmenu', '--prompt', 'Shortcuts'), ('menu',), ('wallpaper',)):
            with self.subTest(command=command):
                log = self.root / 'calls'
                log.unlink(missing_ok=True)
                release = self.root / 'release'
                release.unlink(missing_ok=True)
                self.mock_command('wofi', "import time\n"
                                  "with open(os.environ['CALLS'], 'a') as f: f.write('wofi\\n')\n"
                                  "if 'HOLD' in os.environ:\n"
                                  "    while not os.path.exists(os.environ['HOLD']): time.sleep(.01)\n"
                                  "sys.exit(1)\n")
                with subprocess.Popen([sys.executable, str(SCRIPT), *command],
                                      env={**self.env, 'HOLD': str(release)},
                                      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) as first:
                    try:
                        deadline = time.monotonic() + 3
                        while not log.exists() and time.monotonic() < deadline:
                            time.sleep(.01)
                        self.assertEqual(self.calls(), ['wofi'])
                        repeated = self.run_theme(*command)
                        self.assertEqual(repeated.returncode, 1)
                        self.assertEqual(repeated.stdout, '')
                        self.assertEqual(self.calls(), ['wofi'])
                        self.run_theme('wofi', '--dmenu', '--prompt', 'Clipboard')
                        self.assertEqual(self.calls(), ['wofi', 'wofi'])
                    finally:
                        release.touch()
                        first.wait(timeout=3)
                self.run_theme(*command)
                self.assertEqual(self.calls(), ['wofi', 'wofi', 'wofi'])

    def test_current_initializes_generated_files(self):
        self.assertEqual(self.run_theme('current').stdout.strip(), 'mocha')
        state = self.root / 'state/dotfiles-theme'
        self.assertEqual(os.readlink(state / 'current'), 'mocha')
        self.assertIn((self.root / 'config/waybar/style.css').as_uri(),
                      (state / 'mocha/waybar.css').read_text())

    def test_invalid_selection_is_repaired(self):
        state = self.root / 'state/dotfiles-theme'
        state.mkdir(parents=True)
        (state / 'current').symlink_to('invalid')
        self.assertEqual(self.run_theme('current').stdout.strip(), 'mocha')
        self.assertEqual(os.readlink(state / 'current'), 'mocha')

    def test_launch_paths_and_forwarded_arguments(self):
        for command in ('waybar', 'wofi', 'hyprpaper'):
            self.mock_command(command, "with open(os.environ['CALLS'], 'a') as f: f.write(repr(sys.argv) + '\\n')\n")
        self.assertEqual(self.run_theme('set', 'gruvbox').returncode, 0)
        for args in (('waybar',), ('wofi', '--show', 'drun'), ('hyprpaper',)):
            self.assertEqual(self.run_theme(*args).returncode, 0)
        calls = self.calls()
        state = self.root / 'state/dotfiles-theme'
        self.assertIn(str(state / 'current/waybar.css'), calls[0])
        self.assertIn(str(state / 'gruvbox/wofi.css'), calls[1])
        self.assertIn("'--show', 'drun'", calls[1])
        self.assertIn(str(state / 'gruvbox/hyprpaper.conf'), calls[2])
        config = (state / 'gruvbox/hyprpaper.conf').read_text()
        self.assertIn('monitor =\n', config)
        self.assertIn('fit_mode = cover', config)
        self.assertIn(str(self.root / 'config/hypr/wallpapers/cool.jpg'), config)
        css = (state / 'gruvbox/wofi.css').read_text()
        self.assertLess(css.index((self.root / 'config/wofi/style.css').as_uri()),
                        css.index((self.root / 'config/waybar/gruvbox.css').as_uri()))

    def test_session_switch_rejects_error_response(self):
        self.env['HYPRLAND_INSTANCE_SIGNATURE'] = 'test-session'
        self.mock_command('hyprctl', "print('wallpaper failed', file=sys.stderr)\nsys.exit(1)\n")
        result = self.run_theme('set', 'gruvbox')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('wallpaper failed', result.stderr)
        self.assertEqual(self.run_theme('current').stdout.strip(), 'mocha')

    def test_session_switch_and_same_theme_noop(self):
        self.env['HYPRLAND_INSTANCE_SIGNATURE'] = 'test-session'
        self.mock_command('hyprctl', "with open(os.environ['CALLS'], 'a') as f: f.write(repr(sys.argv) + '\\n')\n")
        self.assertEqual(self.run_theme('set', 'gruvbox').returncode, 0)
        self.assertEqual(self.run_theme('set', 'gruvbox').returncode, 0)
        self.assertEqual(len(self.calls()), 1)
        self.assertIn(',' + str(self.root / 'config/hypr/wallpapers/cool.jpg') + ',cover', self.calls()[0])
        self.assertEqual(self.run_theme('current').stdout.strip(), 'gruvbox')

    def test_menu_cancel_does_not_switch(self):
        self.mock_command('wofi', "open(os.environ['CALLS'], 'w').write('\\n'.join(sys.argv[1:]))\nsys.exit(1)\n")
        self.assertEqual(self.run_theme('menu').returncode, 0)
        args = self.calls()
        self.assertEqual(args[args.index('--height') + 1], '172')
        self.assertNotIn('--lines', args)
        self.assertEqual(self.run_theme('current').stdout.strip(), 'mocha')

    def test_menu_switches_selection(self):
        self.mock_command('wofi', "print('Gruvbox Dark')\n")
        self.assertEqual(self.run_theme('menu').returncode, 0)
        self.assertEqual(self.run_theme('current').stdout.strip(), 'gruvbox')

    def test_missing_asset_does_not_switch(self):
        (self.root / 'config/waybar/gruvbox.css').unlink()
        result = self.run_theme('set', 'gruvbox')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('missing theme asset', result.stderr)
        self.assertEqual(self.run_theme('current').stdout.strip(), 'mocha')

    def test_default_and_persistent_selection(self):
        self.assertEqual(self.run_theme('current').stdout.strip(), 'mocha')
        self.assertEqual(self.run_theme('set', 'gruvbox').returncode, 0)
        self.assertEqual(self.run_theme('current').stdout.strip(), 'gruvbox')
        self.assertNotEqual(self.run_theme('set', 'invalid').returncode, 0)
        self.assertEqual(self.run_theme('current').stdout.strip(), 'gruvbox')

    def test_wallpaper_selection_persists_across_theme_switch(self):
        image = self.root / 'config/hypr/wallpapers/forest.webp'
        image.touch()
        self.mock_command('wofi', "data = sys.stdin.read().splitlines()\nprint(next(line for line in data if line.endswith('Forest')))\n")
        self.env['HYPRLAND_INSTANCE_SIGNATURE'] = 'test-session'
        self.mock_command('hyprctl', "with open(os.environ['CALLS'], 'a') as f: f.write(repr(sys.argv) + '\\n')\n")
        self.assertEqual(self.run_theme('wallpaper').returncode, 0)
        self.assertEqual(self.run_theme('set', 'gruvbox').returncode, 0)
        self.assertEqual(len(self.calls()), 1)
        self.mock_command('hyprpaper', "sys.exit(0)\n")
        self.assertEqual(self.run_theme('hyprpaper').returncode, 0)
        self.assertIn(str(image), (self.root / 'state/dotfiles-theme/gruvbox/hyprpaper.conf').read_text())

    def test_wallpaper_menu_filters_entries_and_cancel(self):
        directory = self.root / 'config/hypr/wallpapers'
        for name in ('nice.jpeg', 'bad:entry.png', 'bad,entry.jpg', 'file.svg'):
            (directory / name).touch()
        self.mock_command('wofi', "open(os.environ['CALLS'], 'w').write(repr(sys.argv) + '\\n' + sys.stdin.read())\nsys.exit(1)\n")
        self.assertEqual(self.run_theme('wallpaper').returncode, 0)
        menu = '\n'.join(self.calls())
        self.assertIn('--allow-images', menu)
        self.assertIn('--parse-search', menu)
        self.assertIn('image_size=96', menu)
        self.assertIn('img:' + str(directory / 'nice.jpeg') + ':text:Nice', menu)
        self.assertIn('Use theme wallpaper', menu)
        self.assertNotIn('bad:entry', menu)
        self.assertNotIn('bad,entry', menu)
        self.assertNotIn('file.svg', menu)
        self.assertFalse((self.root / 'state/dotfiles-theme/wallpaper').exists())

    def test_wallpaper_reset_uses_current_theme(self):
        self.mock_command('wofi', "print(next(line for line in sys.stdin.read().splitlines() if ':text:Japan Alley' in line))\n")
        self.assertEqual(self.run_theme('wallpaper').returncode, 0)
        self.assertEqual(self.run_theme('set', 'gruvbox').returncode, 0)
        self.env['HYPRLAND_INSTANCE_SIGNATURE'] = 'test-session'
        self.mock_command('hyprctl', "with open(os.environ['CALLS'], 'a') as f: f.write(repr(sys.argv) + '\\n')\n")
        self.mock_command('wofi', "print('Use theme wallpaper')\n")
        self.assertEqual(self.run_theme('wallpaper').returncode, 0)
        self.assertIn('cool.jpg', self.calls()[0])
        self.assertFalse((self.root / 'state/dotfiles-theme/wallpaper').exists())
        self.mock_command('hyprpaper', 'sys.exit(0)\n')
        self.assertEqual(self.run_theme('hyprpaper').returncode, 0)
        self.assertIn('cool.jpg', (self.root / 'state/dotfiles-theme/gruvbox/hyprpaper.conf').read_text())

    def test_wallpaper_rejects_unoffered_output_and_failed_ipc(self):
        self.env['HYPRLAND_INSTANCE_SIGNATURE'] = 'test-session'
        self.mock_command('hyprctl', "print('failed wallpaper', file=sys.stderr)\nsys.exit(1)\n")
        self.mock_command('wofi', "print('/tmp/other.png')\n")
        self.assertEqual(self.run_theme('wallpaper').returncode, 0)
        self.mock_command('wofi', "print(next(line for line in sys.stdin.read().splitlines() if ':text:Cool' in line))\n")
        result = self.run_theme('wallpaper')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('failed wallpaper', result.stderr)
        self.assertFalse((self.root / 'state/dotfiles-theme/wallpaper').exists())

    def test_missing_override_falls_back_to_theme(self):
        state = self.root / 'state/dotfiles-theme'
        state.mkdir(parents=True)
        (state / 'wallpaper').write_text('../outside.png')
        self.mock_command('hyprpaper', 'sys.exit(0)\n')
        self.assertEqual(self.run_theme('hyprpaper').returncode, 0)
        self.assertIn('japan-alley.png', (state / 'mocha/hyprpaper.conf').read_text())

    def test_wallpaper_selection_disappearing_while_menu_open(self):
        image = self.root / 'config/hypr/wallpapers/cool.jpg'
        self.mock_command('wofi', "lines = sys.stdin.read().splitlines()\nline = next(line for line in lines if ':text:Cool' in line)\nos.unlink(os.path.join(os.environ['XDG_CONFIG_HOME'], 'hypr/wallpapers/cool.jpg'))\nprint(line)\n")
        self.env['HYPRLAND_INSTANCE_SIGNATURE'] = 'test-session'
        self.assertEqual(self.run_theme('wallpaper').returncode, 0)
        self.assertFalse(image.exists())
        self.assertFalse((self.root / 'state/dotfiles-theme/wallpaper').exists())
