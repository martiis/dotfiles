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

    def test_bluetooth_opens_bluetui_in_floating_terminal(self):
        panel = load_script()
        command = panel.BLUETOOTH_COMMAND
        self.assertEqual(command, [str(SCRIPT.with_name('dotfiles-float-tui')), 'dotfiles-bluetooth',
                                   'Bluetooth', 'bluetui'])
        rules = (SCRIPT.parents[2] / '.config/hypr/hyprland.lua').read_text()
        self.assertIn('class = "^dotfiles-bluetooth$"', rules)

    def test_wofi_only_accepts_listed_entries(self):
        panel = load_script()
        for returncode, output, expected in [(0, 'Power\n', 'Power'),
                                             (0, 'Restart\n', None),
                                             (1, 'Power\n', None)]:
            with self.subTest(returncode=returncode, output=output):
                result = subprocess.CompletedProcess(['wofi'], returncode, stdout=output)
                with patch.object(panel.subprocess, 'run', return_value=result) as run:
                    self.assertEqual(panel.choose('System Actions', ('Bluetooth', 'Power')), expected)
                    command = run.call_args.args[0]
                    self.assertIn('--no-custom-entry', command)
                    self.assertEqual(command[command.index('--width') + 1], '400')
                    self.assertEqual(command[command.index('--lines') + 1], '2')
                    self.assertEqual(run.call_args.kwargs['input'], 'Bluetooth\nPower\n')

    def test_system_menu_power_requires_confirmation(self):
        panel = load_script()
        for answer in (None, 'Cancel', 'Shut Down'):
            with self.subTest(answer=answer), \
                 patch.object(panel, 'choose', side_effect=['Power', 'Shut Down', answer]) as choose, \
                 patch.object(panel, 'run_power_action') as run:
                panel.system_menu()
                choose.assert_any_call('Shut Down?', ('Cancel', 'Shut Down'))
                if answer == 'Shut Down':
                    run.assert_called_once_with('Shutdown')
                else:
                    run.assert_not_called()

    def test_system_menu_marks_current_power_profile(self):
        panel = load_script()
        with patch.object(panel, 'choose', side_effect=['Power Profile', 'Power Saver']) as choose, \
             patch.object(panel, 'power_profile_state', return_value=('balanced', ['balanced', 'power-saver'])), \
             patch.object(panel.subprocess, 'run') as run:
            panel.system_menu()
            choose.assert_any_call('Power Profile', {'Balanced (current)': 'balanced', 'Power Saver': 'power-saver'})
            run.assert_called_once_with(['powerprofilesctl', 'set', 'power-saver'], check=True)

    def test_system_menu_shows_keep_awake_state(self):
        panel = load_script()
        for enabled, action in [(True, 'Turn Off'), (False, 'Turn On')]:
            with self.subTest(enabled=enabled), \
                 patch.object(panel, 'choose', side_effect=['Keep Awake', action]) as choose, \
                 patch.object(panel, 'is_keep_awake', return_value=enabled), \
                 patch.object(panel, 'set_keep_awake') as set_keep_awake:
                panel.system_menu()
                choose.assert_any_call(f'Keep Awake: {"On" if enabled else "Off"}', (action,))
                set_keep_awake.assert_called_once_with(not enabled)

    def test_system_menu_opens_the_same_bluetooth_manager_as_the_panel(self):
        panel = load_script()
        with patch.object(panel, 'choose', return_value='Bluetooth'), \
             patch.object(panel.subprocess, 'Popen') as launch:
            panel.system_menu()
            launch.assert_called_once_with(panel.BLUETOOTH_COMMAND, start_new_session=True)

    def test_network_pickers_launch_with_hyprlands_limited_path(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            bin_dir = root / 'bin'
            bin_dir.mkdir()
            menu = root / SCRIPT.name
            menu.write_bytes(SCRIPT.read_bytes())
            wofi = bin_dir / 'wofi'
            wofi.write_text('#!/bin/sh\nread -r entry || exit 1\nwhile [ "$entry" != "$CHOICE" ]; do\n'
                            '  read -r entry || exit 1\ndone\nprintf "%s\\n" "$entry"\n')
            wofi.chmod(0o755)
            launcher = root / 'dotfiles-float-tui'
            launcher.write_text('#!/bin/sh\nprintf "%s\\n" "$@"\n')
            launcher.chmod(0o755)
            cases = [
                ('--menu', 'Bluetooth', ['dotfiles-bluetooth', 'Bluetooth', 'bluetui']),
                ('--menu', 'Wi-Fi', ['dotfiles-wifi', 'Wi-Fi Networks', 'nmtui', 'connect']),
                ('--wifi', '', ['dotfiles-wifi', 'Wi-Fi Networks', 'nmtui', 'connect']),
            ]
            for mode, choice, expected in cases:
                with self.subTest(mode=mode, choice=choice):
                    result = subprocess.run(['python3', str(menu), mode],
                                            env={'PATH': f'{bin_dir}:/usr/local/bin:/usr/bin', 'CHOICE': choice},
                                            capture_output=True, text=True, timeout=5)
                    self.assertEqual(result.returncode, 0, result.stderr)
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
