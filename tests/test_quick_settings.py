import importlib.machinery
import importlib.util
import json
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

    def test_power_profiles_load_in_one_service_call(self):
        panel = load_script()
        listing = json.dumps({'data': [{
            'ActiveProfile': {'data': 'balanced'},
            'Profiles': {'data': [
                {'Profile': {'data': 'power-saver'}},
                {'Profile': {'data': 'balanced'}, 'CpuDriver': {'data': 'intel_pstate'}},
                {'Profile': {'data': 'performance'}},
            ]},
        }]})
        with patch.object(panel, 'output', return_value=listing) as output:
            self.assertEqual(panel.power_profile_state(),
                             ('balanced', ['performance', 'balanced', 'power-saver']))
            output.assert_called_once()
            self.assertIn('GetAll', output.call_args.args)

    def test_unavailable_power_profile_service(self):
        panel = load_script()
        with patch.object(panel, 'output', return_value=''):
            self.assertEqual(panel.power_profile_state(), ('', []))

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
