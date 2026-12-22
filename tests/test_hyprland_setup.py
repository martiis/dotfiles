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
        ignore = ROOT / "desktop/hyprland/session/.stow-local-ignore"
        if ignore.exists():
            shutil.copy(ignore, session.parents[1] / ignore.name)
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
        for name in ("bash", "dirname", "stow", "perl", "mkdir", "mktemp", "rm"):
            if executable := shutil.which(name):
                (self.bin / name).symlink_to(executable)
        for name in ("sudo", "pacman", "dconf", "pipx", "xdg-mime"):
            path = self.bin / name
            body = '[[ -d $HOME/.config ]] || exit 1\n' if name == "xdg-mime" else ""
            path.write_text(f'#!/bin/bash\n{body}printf "%s:%s\\n" "{name}" "$*" >> "$MOCK_LOG"\n')
            path.chmod(0o700)
        self.env = {"HOME": str(self.home), "PATH": str(self.bin),
                    "MOCK_LOG": str(self.log), "DOTFILES_OS_RELEASE": str(self.release)}

    def mock_flea_download(self, checksum_passes=True):
        curl = self.bin / "curl"
        curl.write_text('''#!/bin/bash
while [[ $1 != https:* ]]; do shift; done
printf 'curl:%s\\n' "$1" >> "$MOCK_LOG"
[[ $2 == -o ]] || exit 1
printf '%s\\n' 'printf "flea-installer:%s\\n" "$*" >> "$MOCK_LOG"' > "$3"
''')
        curl.chmod(0o700)
        sha256sum = self.bin / "sha256sum"
        sha256sum.write_text(f'''#!/bin/bash
read -r digest file
[[ $digest =~ ^[a-f0-9]{{64}}$ && -f $file ]] || exit 2
printf 'sha256sum:%s\\n' "$*" >> "$MOCK_LOG"
exit {int(not checksum_passes)}
''')
        sha256sum.chmod(0o700)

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

    def test_python_caches_are_excluded_from_stow_and_setup(self):
        session = self.repo / "desktop/hyprland/session"
        bin_dir = session / ".local/bin"
        cache = bin_dir / "__pycache__"
        cache.mkdir(parents=True)
        (cache / "dotfiles_app_themes.cpython-314.pyc").write_bytes(b"cache")
        (bin_dir / "standalone.pyc").write_bytes(b"cache")
        (bin_dir / "standalone.pyo").write_bytes(b"cache")
        (bin_dir / "tool.py").write_text("print('tool')\n")
        stow = ["stow", "--no-folding", "-d", str(session.parent), "-t", str(self.home)]

        direct = subprocess.run(stow + ["-n", "-v", "session"], env=self.env,
                                text=True, capture_output=True, check=True)
        for output in (direct.stdout + direct.stderr, self.run_setup()):
            self.assertIn("tool.py", output)
            self.assertNotIn("__pycache__", output)
            self.assertNotIn("standalone.pyc", output)
            self.assertNotIn("standalone.pyo", output)
        self.run_setup("--apply")
        self.assertTrue((self.home / ".local/bin/tool.py").is_symlink())
        self.assertFalse((self.home / ".local/bin/__pycache__").exists())
        self.assertFalse((self.home / ".local/bin/standalone.pyc").exists())
        self.assertFalse((self.home / ".local/bin/standalone.pyo").exists())
        subprocess.run(stow + ["-D", "session"], env=self.env, check=True)
        self.assertFalse((self.home / ".local/bin/tool.py").exists())
        self.assertTrue((cache / "dotfiles_app_themes.cpython-314.pyc").exists())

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
        self.assertIn("Would install Flea", output)
        self.assertFalse(self.log.exists())
        self.mock_flea_download()
        sudo = self.bin / "sudo"
        sudo.write_text('#!/bin/bash\n[ ! -e "$HOME/.config/hypr/hyprland.lua" ] || exit 1\nprintf "%s\\n" "$*" >> "$MOCK_LOG"\n')
        self.run_setup("--packages", "--apply")
        self.assertEqual(self.log.read_text().splitlines(), [
            "pacman -S --needed hyprland waybar",
            "pipx:install terminaltexteffects==0.15.0",
            "curl:https://raw.githubusercontent.com/thisisgm/flea/v0.5.2/packaging/install.sh",
            "sha256sum:--check --strict --status",
            "flea-installer:--version 0.5.2",
            "xdg-mime:default com.thisisgm.flea.desktop inode/directory",
        ])
        self.assertTrue((self.home / ".config/hypr/hyprland.lua").is_symlink())

    def test_existing_flea_install_is_reused(self):
        launcher = self.home / ".local/bin/flea"
        launcher.parent.mkdir(parents=True)
        launcher.touch(mode=0o700)
        data = self.home / "custom-data"
        self.env["XDG_DATA_HOME"] = str(data)
        desktop = data / "applications/com.thisisgm.flea.desktop"
        desktop.parent.mkdir(parents=True)
        desktop.touch()
        self.run_setup("--packages", "--apply")
        self.assertIn("xdg-mime:default com.thisisgm.flea.desktop inode/directory",
                      self.log.read_text().splitlines())

    def test_flea_checksum_failure_stops_before_running_installer(self):
        self.mock_flea_download(checksum_passes=False)
        output = self.run_setup("--packages", "--apply", success=False)
        self.assertIn("Flea installer checksum does not match", output)
        self.assertNotIn("flea-installer:", self.log.read_text())
        self.assertNotIn("xdg-mime:", self.log.read_text())
        self.assertFalse((self.home / ".config/hypr/hyprland.lua").exists())

    def test_rejects_invalid_options_and_xdg_directory(self):
        for args in (("--unknown",), ("--apply", "--apply"), ("--packages", "--packages")):
            with self.subTest(args=args):
                self.run_setup(*args, success=False)
        self.env["XDG_CONFIG_HOME"] = str(self.home / "elsewhere")
        self.run_setup("--apply", success=False)
        self.assertEqual(list(self.home.iterdir()), [])
        self.assertFalse(self.log.exists())
