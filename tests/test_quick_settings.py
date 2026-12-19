import importlib.machinery
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time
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
    def test_quickshell_panel_has_controls_and_async_state_reads(self):
        qml = (SCRIPT.parents[2] / '.config/quickshell/quick-settings/shell.qml').read_text()
        for control in ('Volume', 'Brightness', 'Power profile', 'Keep Awake', 'Bluetooth',
                        'Suspend', 'Log Out', 'Restart', 'Shut Down'):
            self.assertIn(control, qml)
        for command in ('wpctl', 'brightnessctl', 'busctl', 'systemctl', 'dotfiles-hypr-power'):
            self.assertIn(command, qml)
        self.assertIn('Process {', qml)
        self.assertIn('sequence: "Escape"', qml)

    def test_default_toggles_quickshell(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            qs = root / 'qs'
            qs.write_text('#!/bin/sh\nprintf "%s\n" "$*" >> "$CALLS"\n'
                          'case "$1" in ipc) exit "${IPC_STATUS}";; esac\n')
            qs.chmod(0o755)
            config = SCRIPT.resolve().parents[2] / '.config/quickshell/quick-settings'
            for status, expected in [(0, [f'ipc -p {config} call quickSettings dismiss']),
                                     (1, [f'ipc -p {config} call quickSettings dismiss',
                                          f'-p {config} --no-duplicate'])]:
                calls = root / 'calls'
                calls.unlink(missing_ok=True)
                result = subprocess.run(['/usr/bin/python3', str(SCRIPT)],
                                        env={'PATH': directory, 'CALLS': str(calls), 'IPC_STATUS': str(status)},
                                        capture_output=True, text=True, timeout=5)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(calls.read_text().splitlines(), expected)

    def test_launcher_uses_installed_config_when_source_config_is_absent(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            launcher = root / 'bin/dotfiles-quick-settings'
            launcher.parent.mkdir()
            launcher.write_bytes(SCRIPT.read_bytes())
            qs = root / 'bin/qs'
            qs.write_text('#!/bin/sh\nprintf "%s\n" "$*" >> "$CALLS"\n'
                          'case "$1" in ipc) exit 1;; esac\n')
            qs.chmod(0o755)
            calls = root / 'calls'
            result = subprocess.run(['/usr/bin/python3', str(launcher)],
                                    env={'PATH': str(qs.parent), 'HOME': directory, 'CALLS': str(calls)},
                                    capture_output=True, text=True, timeout=5)
            self.assertEqual(result.returncode, 0, result.stderr)
            config = root / '.config/quickshell/quick-settings'
            self.assertEqual(calls.read_text().splitlines(),
                             [f'ipc -p {config} call quickSettings dismiss', f'-p {config} --no-duplicate'])

    def test_quickshell_palette_matches_generated_theme_file(self):
        qml = (SCRIPT.parents[2] / '.config/quickshell/quick-settings/shell.qml').read_text()
        theme = SCRIPT.with_name('dotfiles-theme').read_text()
        self.assertIn('/dotfiles-theme/current/quick-settings.css', qml)
        self.assertIn("atomic_write(directory / 'quick-settings.css', css)", theme)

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
                    self.assertEqual(command[command.index('--height') + 1], '172')
                    self.assertNotIn('--lines', command)
                    self.assertEqual(run.call_args.kwargs['input'], 'Bluetooth\nPower\n')

    def test_system_menu_launches_screensaver(self):
        panel = load_script()
        with patch.object(panel, 'choose', return_value='Screensaver') as choose, \
             patch.object(panel.subprocess, 'run') as run:
            panel.system_menu()
            self.assertIn('Screensaver', choose.call_args.args[1])
            run.assert_called_once_with(['qs', '-n', '-d', '-c', 'screensaver'], check=True)

    def test_system_menu_power_requires_confirmation(self):
        panel = load_script()
        for label, action in [('Suspend', 'Suspend'), ('Log Out', 'Logout'),
                              ('Restart', 'Restart'), ('Shut Down', 'Shutdown')]:
            for answer in (None, 'Cancel', label):
                with self.subTest(label=label, answer=answer), \
                     patch.object(panel, 'choose', side_effect=[label, answer]) as choose, \
                     patch.object(panel, 'run_power_action') as run:
                    panel.system_menu()
                    self.assertIn(label, choose.call_args_list[0].args[1])
                    self.assertNotIn('Power', choose.call_args_list[0].args[1])
                    choose.assert_called_with(f'{label}?', ('Cancel', label))
                    if answer == label:
                        run.assert_called_once_with(action)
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

    def test_wifi_uses_terminal_defaults_and_contrasting_selection(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            menu = root / SCRIPT.name
            menu.write_bytes(SCRIPT.read_bytes())
            launcher = root / 'dotfiles-float-tui'
            launcher.write_text('#!/bin/sh\nprintf "%s\\n" "$NEWT_COLORS"\n')
            launcher.chmod(0o755)
            result = subprocess.run(['python3', str(menu), '--wifi'], capture_output=True, text=True, timeout=5)
            self.assertEqual(result.returncode, 0, result.stderr)
            colors = dict(item.split('=') for item in result.stdout.strip().split(';'))
            for role in ('root', 'window', 'listbox', 'textbox', 'label', 'title'):
                self.assertEqual(colors[role], 'default,default')
            self.assertEqual(colors['actlistbox'], 'black,cyan')
            self.assertEqual(colors['actsellistbox'], 'black,cyan')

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
            alacritty = root / 'dotfiles-alacritty'
            alacritty.write_text('#!/bin/sh\nprintf "%s\\n" "$@"\n')
            alacritty.chmod(0o755)
            cases = [
                ('--menu', 'System Monitor', ['-e', str(root / 'dotfiles-btop')]),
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

    def test_open_floating_tui_rejects_repeated_launches_but_can_reopen(self):
        launcher = SCRIPT.with_name('dotfiles-float-tui')
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            log, release = root / 'calls', root / 'release'
            commands = {
                'alacritty': 'printf "%s\\n" "$2" >> "$CALLS"\n'
                             'while [ -n "$HOLD" ] && [ ! -e "$HOLD" ]; do sleep .01; done\n',
                'hyprctl': 'if [ "$1" = -j ]; then printf \'%s\\n\' '
                           "'[{\"class\":\"dotfiles-wifi\",\"at\":[0,0],\"size\":[10,10]},"
                           "{\"class\":\"dotfiles-bluetooth\",\"at\":[0,0],\"size\":[10,10]}]'\nfi\n",
            }
            for name, body in commands.items():
                cmd = root / name
                cmd.write_text('#!/bin/sh\n' + body)
                cmd.chmod(0o755)
            wrapper = root / '.local/bin/dotfiles-alacritty'
            wrapper.parent.mkdir(parents=True)
            wrapper.symlink_to(SCRIPT.with_name('dotfiles-alacritty'))
            env = {**os.environ, 'HOME': directory, 'XDG_STATE_HOME': str(root / 'state'),
                   'PATH': f'{root}:/usr/bin:/bin', 'CALLS': str(log),
                   'XDG_RUNTIME_DIR': directory, 'HYPRLAND_INSTANCE_SIGNATURE': 'test-session'}
            args = [str(launcher), 'dotfiles-wifi', 'Wi-Fi', 'nmtui']
            with subprocess.Popen(args, env={**env, 'HOLD': str(release)}) as first:
                try:
                    deadline = time.monotonic() + 3
                    while not log.exists() and time.monotonic() < deadline:
                        time.sleep(.01)
                    self.assertEqual(log.read_text().splitlines(), ['dotfiles-wifi'])
                    subprocess.run(args, env=env, timeout=3)
                    self.assertEqual(log.read_text().splitlines(), ['dotfiles-wifi'])
                    subprocess.run([launcher, 'dotfiles-bluetooth', 'Bluetooth', 'bluetui'], env=env, timeout=3)
                    self.assertEqual(log.read_text().splitlines(), ['dotfiles-wifi', 'dotfiles-bluetooth'])
                finally:
                    release.touch()
                    first.wait(timeout=3)
            subprocess.run(args, env=env, timeout=3, check=True)
            self.assertEqual(log.read_text().splitlines(), ['dotfiles-wifi', 'dotfiles-bluetooth', 'dotfiles-wifi'])

    def test_system_menu_uses_theme_helper(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            menu = root / SCRIPT.name
            menu.write_bytes(SCRIPT.read_bytes())
            helper = root / 'dotfiles-theme'
            helper.write_text('#!/bin/sh\nif [ "$1" = wofi ]; then printf "Theme\\n"; else printf "%s\\n" "$1"; fi\n')
            helper.chmod(0o755)
            wofi = root / 'wofi'
            wofi.write_text('#!/bin/sh\nexit 1\n')
            wofi.chmod(0o755)
            result = subprocess.run(['python3', str(menu), '--menu'], env={'PATH': f'{root}:/usr/bin:/bin'},
                                    capture_output=True, text=True, timeout=5)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout.strip(), 'menu')

    def test_wallpaper_opens_theme_wallpaper_menu(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            menu = root / SCRIPT.name
            menu.write_bytes(SCRIPT.read_bytes())
            helper = root / 'dotfiles-theme'
            helper.write_text('#!/bin/sh\nif [ "$1" = wofi ]; then cat >/dev/null; printf "Wallpaper\\n"; '
                              'else printf "%s\\n" "$@"; fi\n')
            helper.chmod(0o755)
            result = subprocess.run(['python3', str(menu), '--menu'], env={'PATH': '/usr/bin:/bin'},
                                    capture_output=True, text=True, timeout=5)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout.strip(), 'wallpaper')

    def test_night_light_actions_and_cancel(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            menu = root / SCRIPT.name
            menu.write_bytes(SCRIPT.read_bytes())
            wofi = root / 'wofi'
            wofi.write_text('#!/bin/sh\ncase "$*" in\n'
                            '  *"System Actions"*) choice="Night Light";;\n'
                            '  *"Night Light"*) choice="$CHOICE";;\n'
                            'esac\nwhile IFS= read -r entry; do\n'
                            '  if [ "$entry" = "$choice" ]; then printf "%s\\n" "$entry"; exit 0; fi\n'
                            'done\nexit 1\n')
            wofi.chmod(0o755)
            hyprctl = root / 'hyprctl'
            hyprctl.write_text('#!/bin/sh\nprintf "%s\\n" "$*" >> "$HOME/calls"\nprintf "ok\\n"\n')
            hyprctl.chmod(0o755)
            for choice, expected in [('Warm now', 'hyprsunset temperature 3700'),
                                     ('Off for now', 'hyprsunset identity'),
                                     ('Resume schedule', 'hyprsunset reset'), ('', None)]:
                with self.subTest(choice=choice):
                    calls = root / 'calls'
                    calls.unlink(missing_ok=True)
                    result = subprocess.run(['python3', str(menu), '--menu'],
                                            env={'PATH': f'{root}:/usr/bin:/bin', 'HOME': directory, 'CHOICE': choice},
                                            capture_output=True, text=True, timeout=5)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(calls.read_text().splitlines() if calls.exists() else [],
                                     [expected] if expected else [])

    def test_night_light_reports_ipc_failures(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            menu = root / SCRIPT.name
            menu.write_bytes(SCRIPT.read_bytes())
            wofi = root / 'wofi'
            wofi.write_text('#!/bin/sh\ncase "$*" in\n'
                            '  *"System Actions"*) printf "Night Light\\n";;\n'
                            '  *"Night Light failed"*) printf "%s\\n" "$*" > "$HOME/error";;\n'
                            '  *"Night Light"*) printf "Warm now\\n";;\n'
                            'esac\n')
            wofi.chmod(0o755)
            hyprctl = root / 'hyprctl'
            for response, code in [('socket unavailable', 0), ('ok', 1), ('', None)]:
                with self.subTest(response=response, code=code):
                    if code is None:
                        hyprctl.unlink(missing_ok=True)
                    else:
                        hyprctl.write_text(f'#!/bin/sh\nprintf "%s\\n" "{response}"\nexit {code}\n')
                        hyprctl.chmod(0o755)
                    error = root / 'error'
                    error.unlink(missing_ok=True)
                    result = subprocess.run(['/usr/bin/python3', str(menu), '--menu'],
                                            env={'PATH': directory, 'HOME': directory},
                                            capture_output=True, text=True, timeout=5)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertIn('Night Light failed', error.read_text())

    def test_power_picker_uses_theme_helper(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            power = root / 'dotfiles-hypr-power'
            power.write_bytes(SCRIPT.with_name('dotfiles-hypr-power').read_bytes())
            helper = root / 'dotfiles-theme'
            helper.write_text('#!/bin/sh\nprintf "%s\\n" "$@" > "$HOME/args"\nexit 1\n')
            helper.chmod(0o755)
            wofi = root / 'wofi'
            wofi.write_text('#!/bin/sh\nexit 1\n')
            wofi.chmod(0o755)
            result = subprocess.run(['/bin/sh', str(power)], env={'PATH': f'{root}:/usr/bin:/bin', 'HOME': directory},
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 0)
            self.assertEqual((root / 'args').read_text().splitlines(), ['wofi', '--dmenu', '--prompt', 'Power'])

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
