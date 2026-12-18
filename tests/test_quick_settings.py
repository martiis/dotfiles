import importlib.machinery
import importlib.util
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch


SCRIPT = Path(__file__).resolve().parents[1] / 'desktop/hyprland/session/.local/bin/dotfiles-quick-settings'


def load_script():
    loader = importlib.machinery.SourceFileLoader('quick_settings', str(SCRIPT))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


class QuickSettingsTest(unittest.TestCase):
    def test_power_shortcuts_dispatch_only_supported_actions(self):
        helper = SCRIPT.with_name('dotfiles-hypr-power')
        with tempfile.TemporaryDirectory() as directory:
            for name in ('systemctl', 'hyprctl'):
                command = Path(directory) / name
                command.write_text("#!/bin/sh\nprintf '%s\\n' \"${0##*/}\" \"$@\"\n")
                command.chmod(0o755)
            cases = [
                ('Restart', ['systemctl', 'reboot']),
                ('Suspend', ['systemctl', 'suspend']),
                ('Logout', ['hyprctl', 'dispatch', 'hl.dsp.exit()']),
                ('Shutdown', ['systemctl', 'poweroff']),
                ('Unexpected', []),
            ]
            for action, expected in cases:
                with self.subTest(action=action):
                    result = subprocess.run(['/bin/sh', str(helper), action], env={'PATH': directory},
                                            capture_output=True, text=True)
                    self.assertEqual(result.returncode, 0 if expected else 2)
                    self.assertEqual(result.stdout.splitlines(), expected)

    def test_unavailable_command_has_no_output(self):
        panel = load_script()
        with patch.object(panel.subprocess, 'run', side_effect=FileNotFoundError):
            self.assertEqual(panel.output('missing-command'), '')

    def test_command_output_preserves_profile_indentation(self):
        panel = load_script()
        with patch.object(panel.subprocess, 'run') as run:
            run.return_value.returncode = 0
            run.return_value.stdout = '  performance:\n* balanced:\n'
            self.assertEqual(panel.available_profiles(panel.output('powerprofilesctl', 'list')),
                             ['performance', 'balanced'])

    def test_only_profiles_are_offered(self):
        panel = load_script()
        listing = '  performance:\n    CpuDriver: intel_pstate\n\n* balanced:\n    PlatformDriver: platform_profile\n\n  power-saver:\n'
        self.assertEqual(panel.available_profiles(listing), ['performance', 'balanced', 'power-saver'])

    def test_keep_awake_uses_persistent_named_transient_unit(self):
        panel = load_script()
        with patch.object(panel.subprocess, 'run') as run:
            panel.set_keep_awake(True)
            run.assert_called_once_with([
                'systemd-run', '--user', '--collect', '--unit=dotfiles-keep-awake',
                '--property=PartOf=graphical-session.target',
                'systemd-inhibit', '--what=idle', '--mode=block', 'sleep', 'infinity',
            ], check=True)
            run.reset_mock()
            panel.set_keep_awake(False)
            run.assert_called_once_with([
                'systemctl', '--user', 'stop', 'dotfiles-keep-awake.service',
            ], check=True)


if __name__ == '__main__':
    unittest.main()
