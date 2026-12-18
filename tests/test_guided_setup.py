import os
from pathlib import Path
import pty
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(shutil.which("stow"), "GNU Stow is required")
class GuidedSetupTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.home = root / "home"
        self.home.mkdir()
        self.bin = root / "bin"
        self.bin.mkdir()
        self.log = root / "calls"
        self.gnome_input = root / "gnome-input"
        self.bash = shutil.which("bash")
        for name in ("bash", "dirname", "stow", "python3", "ln", "mktemp", "rm", "cat", "perl"):
            if executable := shutil.which(name):
                (self.bin / name).symlink_to(executable)
        self.env = {
            "HOME": str(self.home),
            "PATH": str(self.bin),
            "MOCK_LOG": str(self.log),
            "GNOME_INPUT": str(self.gnome_input),
            "DOTFILES_OS_RELEASE": str(root / "os-release"),
            "DBUS_SESSION_BUS_ADDRESS": "unix:path=/mock-bus",
        }
        Path(self.env["DOTFILES_OS_RELEASE"]).write_text("ID=arch\n")
        self.mock("pacman", "exit 99")
        self.mock("sudo", 'printf "sudo:%s\\n" "$*" >> "$MOCK_LOG"')
        self.mock("yay", 'printf "yay:%s\\n" "$*" >> "$MOCK_LOG"')
        self.mock("dconf", '''printf 'dconf:%s\n' "$*" >> "$MOCK_LOG"
case "$1" in
  dump) printf '[desktop/interface]\nclock-show-date=false\n' ;;
  load) cat > "$GNOME_INPUT" ;;
  *) exit 99 ;;
esac''')

    def mock(self, name, body):
        path = self.bin / name
        path.write_text(f"#!{self.bash}\nset -eu\n{body}\n")
        path.chmod(0o700)

    def run_setup(self, answers=None, success=True):
        if answers is None:
            input_fd = subprocess.DEVNULL
        else:
            master, input_fd = pty.openpty()
            self.addCleanup(os.close, master)
            self.addCleanup(os.close, input_fd)
            os.write(master, answers.encode())
        result = subprocess.run(
            [self.bash, str(ROOT / "setup.sh")], stdin=input_fd,
            env=self.env, cwd=ROOT, text=True, capture_output=True, timeout=10,
        )
        self.assertEqual(result.returncode == 0, success, result.stdout + result.stderr)
        return result.stdout + result.stderr

    def assert_no_changes(self):
        self.assertFalse(self.log.exists())
        self.assertEqual(list(self.home.iterdir()), [])

    def test_requires_terminal(self):
        self.assertIn("needs a terminal", self.run_setup(success=False))
        self.assert_no_changes()

    def test_enter_skips_everything(self):
        self.assertIn("Nothing selected", self.run_setup("\n\n\n\n\n"))
        self.assert_no_changes()

    def test_no_at_final_confirmation_does_not_apply(self):
        self.assertIn("Setup cancelled", self.run_setup("n\nn\ny\ny\nn\n\n"))
        self.assert_no_changes()

    def test_stow_conflict_stops_all_selected_steps(self):
        settings = self.home / ".config/zed/settings.json"
        settings.parent.mkdir(parents=True)
        settings.write_text("keep this")
        output = self.run_setup("n\nn\ny\ny\nn\ny\n", success=False)
        self.assertIn("Config conflicts found", output)
        self.assertEqual(settings.read_text(), "keep this")
        self.assertFalse(self.log.exists())

    @unittest.skipIf(os.geteuid() == 0, "AUR installs require a regular user")
    def test_apps_install_and_link_without_applying_base(self):
        self.run_setup("n\ny\ny\nn\nn\ny\n")
        self.assertEqual(self.log.read_text().splitlines(), [
            "sudo:pacman -S --needed lazygit ttf-meslo-nerd zed adwaita-fonts",
            "yay:-S --needed herdr-app-bin herdr-core-bin",
        ])
        self.assertTrue((self.home / ".config/herdr-app/settings.json").is_symlink())
        self.assertTrue((self.home / ".config/zed/settings.json").is_symlink())
        self.assertFalse((self.home / ".config/herdr").exists())
        self.assertFalse((self.home / ".zshrc").exists())

    def test_existing_herdr_binaries_do_not_require_aur_helper(self):
        (self.bin / "yay").unlink()
        for command in ("herdr-app", "herdr-core"):
            self.mock(command, "exit 99")
        self.run_setup("n\ny\nn\nn\nn\ny\n")
        self.assertEqual(self.log.read_text(), "sudo:pacman -S --needed lazygit ttf-meslo-nerd\n")
        self.assertTrue((self.home / ".config/herdr-app/settings.json").is_symlink())
        self.assertFalse((self.home / ".config/zed").exists())

    def test_ubuntu_links_preinstalled_optional_apps_without_package_managers(self):
        Path(self.env["DOTFILES_OS_RELEASE"]).write_text("ID=ubuntu\n")
        for command in ("herdr-app", "herdr-core", "zed"):
            self.mock(command, "exit 99")
        self.run_setup("n\ny\ny\nn\nn\ny\n")
        self.assertTrue((self.home / ".config/herdr-app/settings.json").is_symlink())
        self.assertTrue((self.home / ".config/zed/settings.json").is_symlink())
        self.assertFalse(self.log.exists())

    def test_ubuntu_can_decline_missing_prerequisites(self):
        Path(self.env["DOTFILES_OS_RELEASE"]).write_text("ID=ubuntu\n")
        (self.bin / "python3").unlink()
        self.mock("zed", "exit 99")
        output = self.run_setup("n\nn\ny\nn\nn\nn\n")
        self.assertIn("before it can preview the config links: python3", output)
        self.assertIn("Setup cancelled", output)
        self.assert_no_changes()

    def test_ubuntu_can_install_missing_prerequisite_then_decline_config_changes(self):
        Path(self.env["DOTFILES_OS_RELEASE"]).write_text("ID=ubuntu\n")
        (self.bin / "python3").unlink()
        self.env.update(REAL_PYTHON=shutil.which("python3"), MOCK_BIN=str(self.bin))
        self.mock("apt-get", "exit 99")
        self.mock("zed", "exit 99")
        self.mock("sudo", '''printf "sudo:%s\\n" "$*" >> "$MOCK_LOG"
case "$*" in
  'apt-get update') ;;
  'apt-get install python3') ln -s "$REAL_PYTHON" "$MOCK_BIN/python3" ;;
  *) exit 99 ;;
esac''')
        output = self.run_setup("n\nn\ny\nn\nn\ny\nn\n")
        self.assertIn("Setup preview", output)
        self.assertIn("No configs changed", output)
        self.assertEqual(self.log.read_text().splitlines(), [
            "sudo:apt-get update", "sudo:apt-get install python3",
        ])
        self.assertEqual(list(self.home.iterdir()), [])

    def test_ubuntu_missing_optional_app_stops_before_any_changes(self):
        Path(self.env["DOTFILES_OS_RELEASE"]).write_text("ID=ubuntu\n")
        output = self.run_setup("n\nn\ny\ny\nn\ny\n", success=False)
        self.assertIn("Install Zed", output)
        self.assert_no_changes()

    def test_package_failure_stops_before_linking(self):
        self.mock("sudo", "exit 99")
        self.run_setup("n\nn\ny\nn\nn\ny\n", success=False)
        self.assert_no_changes()

    def test_terminal_only_needs_no_dconf_or_supported_distro(self):
        Path(self.env["DOTFILES_OS_RELEASE"]).write_text("ID=unknown\n")
        (self.bin / "dconf").unlink()
        self.run_setup("n\nn\nn\nn\ny\ny\n")
        link = self.home / ".config/gnome-xdg-terminals.list"
        self.assertTrue(link.is_symlink())
        self.assertEqual(link.resolve(), ROOT / "desktop/gnome/terminal/.config/gnome-xdg-terminals.list")
        self.assertFalse(self.log.exists())

    def test_gnome_backups_are_private_and_precede_import(self):
        self.run_setup("n\nn\nn\ny\nn\ny\n")
        self.assertEqual(self.log.read_text().splitlines(), [
            "dconf:dump /org/gnome/", "dconf:load /",
        ])
        self.assertFalse((self.home / ".config/gnome-xdg-terminals.list").exists())
        backup, = self.home.glob(".dotfiles-gnome-before-v3.*")
        self.assertEqual(backup.stat().st_mode & 0o777, 0o600)
        self.assertEqual(backup.read_text(), "[desktop/interface]\nclock-show-date=false\n")
        self.assertEqual(self.gnome_input.read_bytes(), (ROOT / "desktop/gnome/settings.ini").read_bytes())

    def test_gnome_backup_failure_prevents_import(self):
        self.mock("dconf", 'printf "dconf:%s\\n" "$*" >> "$MOCK_LOG"\nexit 99')
        self.run_setup("n\nn\nn\ny\nn\ny\n", success=False)
        self.assertEqual(self.log.read_text(), "dconf:dump /org/gnome/\n")
        self.assertEqual(list(self.home.iterdir()), [])
