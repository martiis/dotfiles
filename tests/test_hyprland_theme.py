import os
import shutil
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
                    'HERDR_APP_HOME': str(self.root / 'herdr-app'),
                    'DBUS_SESSION_BUS_ADDRESS': 'unix:path=' + str(self.root / 'no-bus'),
                    'XDG_CONFIG_HOME': str(self.root / 'config'),
                    'XDG_STATE_HOME': str(self.root / 'state')}
        for name in ('HYPRLAND_INSTANCE_SIGNATURE', 'WAYLAND_DISPLAY', 'DISPLAY'):
            self.env.pop(name, None)
        for name in ('waybar/style.css', 'waybar/mocha.css', 'waybar/gruvbox.css',
                     'wofi/style.css',
                     'hypr/wallpapers/observatory-blue-hour.jpg',
                     'hypr/wallpapers/observatory-latte.jpg', 'hypr/wallpapers/observatory-gruvbox-dark.jpg',
                     'hypr/wallpapers/observatory-gruvbox-light.jpg'):
            path = self.root / 'config' / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.touch()
        for theme in ('mocha', 'gruvbox'):
            (self.root / 'config/waybar' / (theme + '.css')).write_text(
                ''.join(f'@define-color bar_{role} #123456;\n' for role in
                        ('bg', 'edge', 'text', 'muted', 'accent', 'brand', 'alert')))
        self.bin = self.root / 'bin'
        self.bin.mkdir()
        self.env['PATH'] = str(self.bin) + os.pathsep + self.env['PATH']
        self.env['CALLS'] = str(self.root / 'calls')
        for command in ('gsettings', 'swaync-client'):
            self.mock_command(command, 'sys.exit(0)\n')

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

    def test_selected_palette_generates_quick_settings_colors(self):
        palette = self.root / 'config/waybar/mocha.css'
        palette.write_text(''.join(f'@define-color bar_{role} #{color};\n' for role, color in (
            ('bg', '112233'), ('edge', '223344'), ('text', 'ddeeff'),
            ('muted', 'aabbcc'), ('accent', '778899'), ('brand', '667788'),
            ('alert', 'ff0000'))))
        result = self.run_theme('current')
        self.assertEqual(result.returncode, 0, result.stderr)
        state = self.root / 'state/dotfiles-theme'
        css = (state / 'current/quick-settings.css').read_text()
        self.assertIn('@define-color bar_bg #112233;', css)
        self.assertIn('@define-color bar_alert #ff0000;', css)
        self.assertFalse((state / 'gruvbox/quick-settings.css').exists())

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
        self.assertIn(str(self.root / 'config/hypr/wallpapers/observatory-gruvbox-dark.jpg'), config)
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
        self.assertEqual(len(self.calls()), 2)
        self.assertIn(',' + str(self.root / 'config/hypr/wallpapers/observatory-gruvbox-dark.jpg') + ',cover', self.calls()[0])
        self.assertIn("'reload'", self.calls()[1])
        self.assertEqual(self.run_theme('current').stdout.strip(), 'gruvbox')

    def test_menu_cancel_does_not_switch(self):
        self.mock_command('wofi', "open(os.environ['CALLS'], 'w').write('\\n'.join(sys.argv[1:]))\nsys.exit(1)\n")
        self.assertEqual(self.run_theme('menu').returncode, 0)
        args = self.calls()
        self.assertEqual(args[args.index('--height') + 1], '500')
        self.assertNotIn('--lines', args)
        self.assertEqual(self.run_theme('current').stdout.strip(), 'mocha')

    def test_all_palettes_are_selectable(self):
        palettes = self.root / 'config/waybar'
        shutil.copytree(SCRIPT.parents[2] / '.config/waybar', palettes, dirs_exist_ok=True)
        self.mock_command('wofi', "open(os.environ['CALLS'], 'w').write(sys.stdin.read())\nsys.exit(1)\n")
        self.assertEqual(self.run_theme('menu').returncode, 0)
        self.assertEqual(len(self.calls()), 10)
        for theme in ('latte', 'frappe', 'macchiato', 'mocha', 'gruvbox-light-soft',
                      'gruvbox-light', 'gruvbox-light-hard', 'gruvbox-dark-soft',
                      'gruvbox', 'gruvbox-dark-hard'):
            with self.subTest(theme=theme):
                result = self.run_theme('set', theme)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(self.run_theme('current').stdout.strip(), theme)
                palette = palettes / (theme + '.css')
                for role in ('bg', 'edge', 'text', 'muted', 'accent', 'brand', 'alert'):
                    self.assertRegex(palette.read_text(), rf'@define-color bar_{role} #[0-9a-f]{{6}};')
                for app in ('waybar', 'wofi'):
                    style = self.root / 'state/dotfiles-theme/current' / (app + '.css')
                    self.assertIn(palette.as_uri(), style.read_text())

    def test_menu_switches_selection(self):
        self.mock_command('wofi', "print('Gruvbox Dark')\n")
        self.assertEqual(self.run_theme('menu').returncode, 0)
        self.assertEqual(self.run_theme('current').stdout.strip(), 'gruvbox')

    def test_reapply_refreshes_session_without_wallpaper(self):
        self.assertEqual(self.run_theme('current').returncode, 0)
        self.env['HYPRLAND_INSTANCE_SIGNATURE'] = 'test-session'
        for command in ('hyprctl', 'gsettings', 'swaync-client'):
            self.mock_command(command, "with open(os.environ['CALLS'], 'a') as f: f.write(os.path.basename(sys.argv[0]) + ' ' + ' '.join(sys.argv[1:]) + '\\n')\n")
        result = self.run_theme('set', 'mocha', '--reapply')
        self.assertEqual(result.returncode, 0, result.stderr)
        calls = self.calls()
        self.assertIn('hyprctl reload', calls)
        self.assertIn('gsettings set org.gnome.desktop.interface color-scheme prefer-dark', calls)
        self.assertIn('swaync-client -rs', calls)
        self.assertFalse(any('wallpaper' in call for call in calls))

    def test_startup_publishes_persisted_scheme_without_reload(self):
        palette = self.root / 'config/waybar'
        (palette / 'latte.css').write_text((palette / 'mocha.css').read_text())
        self.assertEqual(self.run_theme('set', 'latte').returncode, 0)
        self.env['HYPRLAND_INSTANCE_SIGNATURE'] = 'test-session'
        for command in ('gsettings', 'hyprctl', 'swaync-client'):
            self.mock_command(command, "with open(os.environ['CALLS'], 'a') as f: f.write(os.path.basename(sys.argv[0]) + ' ' + ' '.join(sys.argv[1:]) + '\\n')\n")
        result = self.run_theme('startup')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.calls(), ['gsettings set org.gnome.desktop.interface color-scheme prefer-light'])

    def test_tailscale_uses_selected_palette_contrast(self):
        palette = self.root / 'config/waybar'
        (palette / 'latte.css').write_text((palette / 'mocha.css').read_text())
        self.mock_command('tailscale', "open(os.environ['CALLS'], 'w').write(' '.join(sys.argv[1:]))\n")
        for theme, contrast in (('mocha', 'light'), ('latte', 'dark')):
            with self.subTest(theme=theme):
                self.assertEqual(self.run_theme('set', theme).returncode, 0)
                result = self.run_theme('tailscale')
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(self.calls(), [f'systray --theme {contrast}:nobg'])

    def test_missing_adapter_is_not_silently_ignored(self):
        (self.bin / 'dotfiles-theme').write_bytes(SCRIPT.read_bytes())
        result = subprocess.run([sys.executable, str(self.bin / 'dotfiles-theme'), 'current'],
                                env=self.env, capture_output=True, text=True, timeout=5)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('dotfiles_app_themes', result.stderr)

    def test_adapter_import_does_not_write_bytecode(self):
        for name in ('dotfiles-theme', 'dotfiles_app_themes.py', 'dotfiles_editor_themes.py', 'dotfiles_zed_theme.py'):
            (self.bin / name).write_bytes(SCRIPT.with_name(name).read_bytes())
        result = subprocess.run([sys.executable, str(self.bin / 'dotfiles-theme'), 'current'],
                                env=self.env, capture_output=True, text=True, timeout=5)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(list(self.bin.rglob('*.pyc')))

    def test_light_scheme_and_refresh_failures_are_best_effort(self):
        palette = self.root / 'config/waybar'
        (palette / 'latte.css').write_text((palette / 'mocha.css').read_text())
        self.env['HYPRLAND_INSTANCE_SIGNATURE'] = 'test-session'
        self.mock_command('hyprctl', 'sys.exit(0)\n')
        self.mock_command('gsettings', "open(os.environ['CALLS'], 'w').write(' '.join(sys.argv[1:]))\nsys.exit(1)\n")
        self.mock_command('swaync-client', 'sys.exit(1)\n')
        result = self.run_theme('set', 'latte')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.calls(), ['set org.gnome.desktop.interface color-scheme prefer-light'])
        self.assertEqual(os.readlink(self.root / 'state/dotfiles-theme/current'), 'latte')

    def test_app_artifacts_use_selected_colors(self):
        source = self.root / 'config/herdr/config.toml'
        source.parent.mkdir(parents=True)
        source.write_text('[theme]\nauto_switch = true\n')
        result = self.run_theme('current')
        self.assertEqual(result.returncode, 0, result.stderr)
        state = self.root / 'state/dotfiles-theme/current'
        self.assertIn('background = "#123456"', (state / 'alacritty.toml').read_text())
        self.assertIn('sidebar_bg = "#123456"', (state / 'herdr.toml').read_text())
        self.assertIn('#123456', (state / 'tmux.conf').read_text())

    def test_borders_and_palette_are_published(self):
        result = self.run_theme('set', 'gruvbox')
        self.assertEqual(result.returncode, 0, result.stderr)
        state = self.root / 'state/dotfiles-theme/current'
        self.assertEqual((state / 'borders').read_text(), '123456ee\n123456ee\n123456aa\n')
        self.assertEqual(len((state / 'palette.css').read_text().splitlines()), 7)

    def test_set_recovers_from_damaged_current_palette(self):
        self.assertEqual(self.run_theme('current').returncode, 0)
        (self.root / 'config/waybar/mocha.css').write_text('invalid')
        result = self.run_theme('set', 'gruvbox')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(os.readlink(self.root / 'state/dotfiles-theme/current'), 'gruvbox')

    def test_invalid_palette_does_not_switch(self):
        self.assertEqual(self.run_theme('current').returncode, 0)
        (self.root / 'config/waybar/gruvbox.css').write_text('@define-color bar_bg #123456;\n')
        result = self.run_theme('set', 'gruvbox')
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(os.readlink(self.root / 'state/dotfiles-theme/current'), 'mocha')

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
        self.assertEqual(len(self.calls()), 2)
        self.assertIn("'reload'", self.calls()[1])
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
        self.mock_command('wofi', "print(next(line for line in sys.stdin.read().splitlines() if ':text:Observatory Latte' in line))\n")
        self.assertEqual(self.run_theme('wallpaper').returncode, 0)
        self.assertEqual(self.run_theme('set', 'gruvbox').returncode, 0)
        self.env['HYPRLAND_INSTANCE_SIGNATURE'] = 'test-session'
        self.mock_command('hyprctl', "with open(os.environ['CALLS'], 'a') as f: f.write(repr(sys.argv) + '\\n')\n")
        self.mock_command('wofi', "print('Use theme wallpaper')\n")
        self.assertEqual(self.run_theme('wallpaper').returncode, 0)
        self.assertIn('observatory-gruvbox-dark.jpg', self.calls()[0])
        self.assertFalse((self.root / 'state/dotfiles-theme/wallpaper').exists())
        self.mock_command('hyprpaper', 'sys.exit(0)\n')
        self.assertEqual(self.run_theme('hyprpaper').returncode, 0)
        self.assertIn('observatory-gruvbox-dark.jpg', (self.root / 'state/dotfiles-theme/gruvbox/hyprpaper.conf').read_text())

    def test_wallpaper_rejects_unoffered_output_and_failed_ipc(self):
        self.env['HYPRLAND_INSTANCE_SIGNATURE'] = 'test-session'
        self.mock_command('hyprctl', "print('failed wallpaper', file=sys.stderr)\nsys.exit(1)\n")
        self.mock_command('wofi', "print('/tmp/other.png')\n")
        self.assertEqual(self.run_theme('wallpaper').returncode, 0)
        self.mock_command('wofi', "print(next(line for line in sys.stdin.read().splitlines() if ':text:Observatory Latte' in line))\n")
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
        self.assertIn('observatory-blue-hour.jpg', (state / 'mocha/hyprpaper.conf').read_text())

    def test_wallpaper_selection_disappearing_while_menu_open(self):
        image = self.root / 'config/hypr/wallpapers/observatory-latte.jpg'
        self.mock_command('wofi', "lines = sys.stdin.read().splitlines()\nline = next(line for line in lines if ':text:Observatory Latte' in line)\nos.unlink(os.path.join(os.environ['XDG_CONFIG_HOME'], 'hypr/wallpapers/observatory-latte.jpg'))\nprint(line)\n")
        self.env['HYPRLAND_INSTANCE_SIGNATURE'] = 'test-session'
        self.assertEqual(self.run_theme('wallpaper').returncode, 0)
        self.assertFalse(image.exists())
        self.assertFalse((self.root / 'state/dotfiles-theme/wallpaper').exists())
