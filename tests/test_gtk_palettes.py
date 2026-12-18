import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

SESSION = Path(__file__).resolve().parents[1] / 'desktop/hyprland/session'
CONFIG = SESSION / '.config'
THEMES = ('latte', 'frappe', 'macchiato', 'mocha', 'gruvbox-light-soft',
          'gruvbox-light', 'gruvbox-light-hard', 'gruvbox-dark-soft',
          'gruvbox', 'gruvbox-dark-hard')


def luminance(color):
    channels = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
              for c in channels]
    return sum(c * weight for c, weight in zip(linear, (0.2126, 0.7152, 0.0722)))


def gtk3_available():
    try:
        result = subprocess.run(["/usr/bin/python3", "-c",
                                 "import gi; gi.require_version('Gtk', '3.0'); from gi.repository import Gtk"],
                                capture_output=True)
    except FileNotFoundError:
        return False
    return result.returncode == 0


class GtkPalettesTest(unittest.TestCase):
    @unittest.skipUnless(gtk3_available(), "system Python with GTK3 is required")
    def test_generated_wofi_styles_parse_without_a_display(self):
        with tempfile.TemporaryDirectory() as temp:
            config = Path(temp) / 'config'
            for app in ('waybar', 'wofi'):
                shutil.copytree(CONFIG / app, config / app)
            wallpapers = config / 'hypr/wallpapers'
            wallpapers.mkdir(parents=True)
            for image in (CONFIG / 'hypr/wallpapers').glob('observatory-*.jpg'):
                (wallpapers / image.name).touch()
            env = {**os.environ, 'HOME': temp, 'XDG_CONFIG_HOME': str(config),
                   'XDG_STATE_HOME': temp, 'NO_AT_BRIDGE': '1',
                   'HERDR_APP_HOME': str(Path(temp) / 'herdr-app'),
                   'DBUS_SESSION_BUS_ADDRESS': 'unix:path=' + str(Path(temp) / 'no-bus')}
            for variable in ('DISPLAY', 'WAYLAND_DISPLAY', 'HYPRLAND_INSTANCE_SIGNATURE'):
                env.pop(variable, None)
            for theme in THEMES:
                with self.subTest(theme=theme):
                    result = subprocess.run([sys.executable, str(SESSION / '.local/bin/dotfiles-theme'),
                                             'set', theme], env=env, capture_output=True, text=True)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    style = Path(temp) / 'dotfiles-theme' / theme / 'wofi.css'
                    result = subprocess.run(['/usr/bin/python3', '-c',
                        'import gi, sys; gi.require_version("Gtk", "3.0"); '
                        'from gi.repository import Gtk; Gtk.CssProvider().load_from_path(sys.argv[1])',
                        str(style)], env=env, capture_output=True, text=True)
                    self.assertEqual(result.returncode, 0, result.stderr)

    def test_light_wofi_labels_contrast_with_background(self):
        css = (CONFIG / 'wofi/style.css').read_text()
        for selector in ('#text', '#entry:selected #text'):
            block = re.search(re.escape(selector) + r'\s*\{([^}]*)\}', css).group(1)
            self.assertRegex(block, r'color:\s*@bar_text\s*;')
        for theme in ('latte', 'gruvbox-light', 'gruvbox-light-hard', 'gruvbox-light-soft'):
            with self.subTest(theme=theme):
                palette = (CONFIG / 'waybar' / (theme + '.css')).read_text()
                colors = dict(re.findall(r'@define-color bar_(\w+) (#[0-9a-f]{6});', palette))
                foreground, background = luminance(colors['text']), luminance(colors['bg'])
                self.assertGreaterEqual((max(foreground, background) + 0.05) /
                                        (min(foreground, background) + 0.05), 4.5)


if __name__ == '__main__':
    unittest.main()
