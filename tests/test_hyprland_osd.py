import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / 'desktop/hyprland/session/.local/bin/dotfiles-osd'


class HyprlandOsdTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.log = self.root / 'calls'
        self.env = {**os.environ, 'PATH': str(self.root), 'OSD_TEST_LOG': str(self.log)}
        self.launch = [sys.executable, str(SCRIPT)]
        self.executable('swayosd-client', 'printf "%s\\n" "$*" >> "$OSD_TEST_LOG"')
        for name in ('wpctl', 'brightnessctl'):
            self.executable(name, 'printf "%s\\n" "$OSD_TEST_VALUE"')

    def executable(self, name, body):
        path = self.root / name
        path.write_text(f'#!/bin/sh\n{body}\n')
        path.chmod(0o755)

    def test_osd_reports_current_level_or_mute_state(self):
        cases = [
            ('volume', 'Volume: 0.62', '--custom-icon=audio-volume-medium-symbolic --custom-progress=0.62 --custom-progress-text=62%'),
            ('volume', 'Volume: 0.62 [MUTED]', '--custom-icon=audio-volume-muted-symbolic --custom-message=Muted'),
            ('microphone', 'Volume: 0.50 [MUTED]', '--custom-icon=microphone-sensitivity-muted-symbolic --custom-message=Microphone muted'),
            ('brightness', 'intel_backlight,backlight,168,21%,800', '--custom-icon=display-brightness-symbolic --custom-progress=0.21 --custom-progress-text=21%'),
        ]
        for kind, value, expected in cases:
            with self.subTest(kind=kind, value=value):
                self.log.unlink(missing_ok=True)
                subprocess.run([*self.launch, kind], env={**self.env, 'OSD_TEST_VALUE': value},
                               check=True, timeout=3)
                self.assertEqual(self.log.read_text().splitlines(), [expected])

    def test_layout_listener_ignores_duplicates_and_other_events(self):
        path = self.root / 'hypr' / 'fixture' / '.socket2.sock'
        path.parent.mkdir(parents=True)
        env = {**self.env, 'XDG_RUNTIME_DIR': str(self.root), 'HYPRLAND_INSTANCE_SIGNATURE': 'fixture'}
        with socket.socket(socket.AF_UNIX) as server:
            server.bind(str(path))
            server.listen()
            server.settimeout(3)
            with subprocess.Popen([*self.launch, 'watch-layout'], env=env) as process:
                connection, _ = server.accept()
                with connection:
                    connection.sendall(b'workspace>>1\nactivelayout>>keyboard,English (US)\n'
                                       b'activelayout>>keyboard,English (US)\nactivelayout>>keyboard,Lithuanian\n')
                self.assertEqual(process.wait(timeout=3), 0)
        self.assertEqual(self.log.read_text().splitlines(), [
            '--custom-icon=input-keyboard-symbolic --custom-message=English (US)',
            '--custom-icon=input-keyboard-symbolic --custom-message=Lithuanian',
        ])

    def test_missing_swayosd_is_a_noop(self):
        (self.root / 'swayosd-client').unlink()
        subprocess.run([*self.launch, 'volume'], env=self.env, check=True, timeout=3)
        self.assertFalse(self.log.exists())


if __name__ == '__main__':
    unittest.main()
