from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(shutil.which("stow"), "GNU Stow is required")
class HyprlandSetupTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.repo = root / "repo"
        shutil.copytree(ROOT / "scripts", self.repo / "scripts")
        shutil.copy(ROOT / "setup.sh", self.repo / "setup.sh")
        session = self.repo / "desktop/hyprland/session/.config/hypr"
        session.mkdir(parents=True)
        (session / "hyprland.lua").write_text("session config\n")
        packages = self.repo / "distro/arch/hyprland.sh"
        packages.parent.mkdir(parents=True)
        packages.write_text('HYPRLAND_PACKAGES=(hyprland waybar)\n')
        self.home = root / "home"
        self.home.mkdir()
        self.bin = root / "bin"
        self.bin.mkdir()
        self.log = root / "calls"
        self.release = root / "os-release"
        self.release.write_text("ID=arch\n")
        for name in ("bash", "dirname", "stow", "perl"):
            if executable := shutil.which(name):
                (self.bin / name).symlink_to(executable)
        for name in ("sudo", "pacman", "dconf"):
            path = self.bin / name
            path.write_text(f'#!/bin/bash\nprintf "%s:%s\\n" "{name}" "$*" >> "$MOCK_LOG"\n')
            path.chmod(0o700)
        self.env = {"HOME": str(self.home), "PATH": str(self.bin),
                    "MOCK_LOG": str(self.log), "DOTFILES_OS_RELEASE": str(self.release)}

    def run_setup(self, *args, success=True):
        result = subprocess.run(["bash", str(self.repo / "setup.sh"), "hyprland", *args],
                                cwd=self.repo, env=self.env, text=True, capture_output=True)
        self.assertEqual(result.returncode == 0, success, result.stdout + result.stderr)
        return result.stdout + result.stderr

    def test_preview_does_not_change_home(self):
        self.run_setup()
        self.assertEqual(list(self.home.iterdir()), [])
        self.assertFalse(self.log.exists())

    def test_apply_links_only_session_without_folding_or_overwriting(self):
        local = self.home / ".config/hypr/local.lua"
        local.parent.mkdir(parents=True)
        local.write_text("private\n")
        base = self.home / ".zshrc"
        base.write_text("base\n")
        gnome = self.home / ".config/gnome/terminal"
        gnome.parent.mkdir(parents=True)
        gnome.write_text("gnome\n")
        self.run_setup("--apply")
        self.assertTrue((local.parent / "hyprland.lua").is_symlink())
        self.assertFalse((self.home / ".config").is_symlink())
        self.assertFalse(local.parent.is_symlink())
        self.assertEqual(local.read_text(), "private\n")
        self.assertEqual(base.read_text(), "base\n")
        self.assertEqual(gnome.read_text(), "gnome\n")
        self.assertFalse(self.log.exists())

    def test_conflict_stops_package_operations(self):
        config = self.home / ".config/hypr/hyprland.lua"
        config.parent.mkdir(parents=True)
        config.write_text("keep\n")
        self.run_setup("--apply", "--packages", success=False)
        self.assertEqual(config.read_text(), "keep\n")
        self.assertFalse(self.log.exists())

    def test_packages_reject_ubuntu(self):
        self.release.write_text("ID=ubuntu\n")
        self.assertIn("Arch only", self.run_setup("--packages", success=False))
        self.assertFalse(self.log.exists())
        self.assertEqual(list(self.home.iterdir()), [])

    def test_package_preview_and_apply(self):
        output = self.run_setup("--packages")
        self.assertIn("hyprland waybar", output)
        self.assertFalse(self.log.exists())
        sudo = self.bin / "sudo"
        sudo.write_text('#!/bin/bash\n[ ! -e "$HOME/.config/hypr/hyprland.lua" ] || exit 1\nprintf "%s\\n" "$*" >> "$MOCK_LOG"\n')
        self.run_setup("--packages", "--apply")
        self.assertEqual(self.log.read_text(), "pacman -S --needed hyprland waybar\n")
        self.assertTrue((self.home / ".config/hypr/hyprland.lua").is_symlink())

    def test_rejects_invalid_options_and_xdg_directory(self):
        for args in (("--unknown",), ("--apply", "--apply"), ("--packages", "--packages")):
            with self.subTest(args=args):
                self.run_setup(*args, success=False)
        self.env["XDG_CONFIG_HOME"] = str(self.home / "elsewhere")
        self.run_setup("--apply", success=False)
        self.assertEqual(list(self.home.iterdir()), [])
        self.assertFalse(self.log.exists())
