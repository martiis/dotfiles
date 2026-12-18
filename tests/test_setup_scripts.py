import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
GIT_BLOCK_COMMANDS = {"delta": "git-delta", "nano": "nano"}


@unittest.skipUnless(shutil.which("stow"), "GNU Stow is required")
class SetupScriptTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.home = self.base / "home"
        self.home.mkdir()
        self.zshrc = self.home / ".zshrc"
        self.original = b'export DEMO_TOKEN="synthetic-secret"\n'
        self.zshrc.write_bytes(self.original)
        self.mock = self.base / "bin"
        self.mock.mkdir()
        self.log = self.base / "external-calls"
        # Fail if a test attempts a package install or clone. Never run either.
        for name in ("sudo", "pacman", "apt-get", "git"):
            self.mock_command(name, 'printf "unexpected\\n" >> "$MOCK_LOG"\nexit 99\n')
        # Commands the Git block invokes; present by default so the host is irrelevant.
        for name in GIT_BLOCK_COMMANDS:
            self.mock_command(name, 'exit 0\n')
        self.env = dict(
            os.environ, HOME=str(self.home), MOCK_LOG=str(self.log),
            PATH=str(self.mock) + os.pathsep + os.environ["PATH"],
            ZSH_CUSTOM=str(self.home / ".oh-my-zsh" / "custom"),
            CDPATH=".",
            DOTFILES_OS_RELEASE=str(self.base / "os-release"),
        )
        self.set_distro("ID=arch\n")

    def set_distro(self, release):
        Path(self.env["DOTFILES_OS_RELEASE"]).write_text(release)

    def mock_command(self, name, body):
        script = self.mock / name
        script.write_text('#!/usr/bin/env bash\n' + body)
        script.chmod(0o700)

    def hide_git_block_commands(self):
        for name in GIT_BLOCK_COMMANDS:
            (self.mock / name).unlink()
        self.hide_commands(set(GIT_BLOCK_COMMANDS))

    def hide_commands(self, hidden):
        visible = self.base / "visible-bin"
        visible.mkdir()
        seen = set()
        for directory in os.environ["PATH"].split(os.pathsep):
            if not directory or not os.path.isdir(directory):
                continue
            for entry in os.scandir(directory):
                if entry.name in hidden or entry.name in seen:
                    continue
                if entry.is_file() and os.access(entry.path, os.X_OK):
                    seen.add(entry.name)
                    (visible / entry.name).symlink_to(entry.path)
        self.env["PATH"] = str(self.mock) + os.pathsep + str(visible)
        self.env["MOCK_BIN"] = str(self.mock)

    def assert_untouched(self):
        self.assertEqual(self.zshrc.read_bytes(), self.original)
        self.assertEqual(set(self.home.iterdir()), {self.zshrc})

    def mock_package_install(self):
        self.mock_command("sudo", 'printf "sudo:%s\\n" "$*" >> "$MOCK_LOG"\n')

    def mock_clone(self, success):
        self.mock_command("git", '''printf "git:%s\\n" "$*" >> "$MOCK_LOG"
target=${@: -1}
printf 'Clone output: %s\\n' "$target"
printf 'Clone diagnostic: %s\\n' "$target" >&2
''' + ('mkdir -p -- "$target/.git"\n' if success else 'exit 1\n'))

    def run_setup(self, *args, command="install", success=True, external=False):
        entrypoint = Path("setup.sh")
        result = subprocess.run(
            ["bash", str(entrypoint), command, *args],
            cwd=ROOT, env=self.env, capture_output=True, timeout=15,
        )
        output = result.stdout + result.stderr
        if b"synthetic-secret" in output or str(self.home).encode() in output:
            self.fail("Setup exposed private values or paths")
        self.assertEqual(result.returncode == 0, success, "Unexpected setup status")
        if not external:
            self.assertFalse(self.log.exists(), "Attempted package installation or cloning")
        return result

    def test_gnome_terminal_preview_and_apply_without_distro_or_dconf(self):
        self.set_distro("ID=unknown\n")
        self.env.pop("DBUS_SESSION_BUS_ADDRESS", None)
        link = self.home / ".config/gnome-xdg-terminals.list"
        self.run_setup(command="gnome-terminal")
        self.assertFalse(link.exists())
        self.assert_untouched()
        self.run_setup("--apply", command="gnome-terminal")
        self.assertTrue(link.is_symlink())
        self.assertEqual(link.resolve(), ROOT / "desktop/gnome/terminal/.config/gnome-xdg-terminals.list")
        self.assertEqual(self.zshrc.read_bytes(), self.original)

    def test_relative_stage_previews_with_cdpath_do_not_write(self):
        for command in ("packages", "stow"):
            with self.subTest(command=command):
                self.run_setup(command=command)
                self.assertEqual(self.zshrc.read_bytes(), self.original)
                self.assertEqual(set(self.home.iterdir()), {self.zshrc})

    def test_preview_with_packages_does_not_write(self):
        result = self.run_setup("--packages")
        self.assertEqual(result.stdout.count(b"Would install Arch packages: stow"), 1)
        installs = [line for line in result.stdout.splitlines()
                    if line.startswith(b"==> Would install Arch packages:")]
        packages = set(b" ".join(installs).split())
        self.assertIn(b"alacritty", packages)
        self.assertIn(b"libpulse", packages)
        self.assertIn(b"yazi", packages)
        self.assertIn(b"ripgrep", packages)
        self.assertNotIn(b"ghostty", packages)
        self.assertEqual(result.stdout.count(b"Would clone TPM."), 1)
        self.assertEqual(self.zshrc.read_bytes(), self.original)
        self.assertEqual(set(self.home.iterdir()), {self.zshrc})

    def test_ubuntu_and_derivatives_preview_apt_packages(self):
        for release in ('ID=ubuntu\nID_LIKE=debian\n', 'ID=linuxmint\nID_LIKE="ubuntu debian"\n'):
            with self.subTest(release=release):
                self.set_distro(release)
                result = self.run_setup("--packages")
                self.assertNotIn(b"Arch packages:", result.stdout)
                lines = [line.split(b": ", 1)[1] for line in result.stdout.splitlines()
                         if line.startswith(b"==> Would install Ubuntu packages:")]
                packages = set(b" ".join(lines).split())
                self.assertTrue({b"pulseaudio-utils", b"fd-find", b"git-delta",
                                 b"tmux", b"zsh"}.issubset(packages))
                self.assertFalse({b"libpulse", b"fd", b"yazi", b"lazygit",
                                  b"ttf-meslo-nerd"}.intersection(packages))
                self.assert_untouched()

    def test_ubuntu_apply_uses_apt_not_pacman(self):
        self.set_distro("ID=ubuntu\n")
        self.mock_package_install()
        self.mock_clone(success=True)
        self.run_setup("--apply", "--packages", external=True)
        transactions = [line for line in self.log.read_text().splitlines()
                        if line.startswith("sudo:")]
        self.assertEqual(len(transactions), 3)
        self.assertTrue(all(call.startswith("sudo:apt-get install ") for call in transactions))
        self.assertFalse(any("-y" in call.split() for call in transactions))
        self.assertTrue((self.home / ".config/alacritty/alacritty.toml").is_symlink())
        self.assertTrue((self.home / ".gitconfig").is_file())

    def test_ubuntu_preview_shows_missing_prerequisites_without_writes(self):
        self.set_distro("ID=ubuntu\n")
        self.hide_commands({"stow", "python3"})
        result = self.run_setup("--packages")
        self.assertIn(b"Showing the package plan only", result.stdout)
        self.assertIn(b"Would refresh APT and install Ubuntu prerequisites: stow python3.", result.stdout)
        self.assert_untouched()

    def test_ubuntu_installs_prerequisites_then_checks_conflicts_before_base_packages(self):
        self.set_distro("ID=ubuntu\n")
        self.hide_commands({"stow", "python3"})
        self.env.update(REAL_STOW=shutil.which("stow"), REAL_PYTHON=shutil.which("python3"))
        self.mock_command("sudo", '''printf "sudo:%s\\n" "$*" >> "$MOCK_LOG"
case "$*" in
  'apt-get update') ;;
  'apt-get install stow python3')
    ln -s "$REAL_STOW" "$MOCK_BIN/stow"
    ln -s "$REAL_PYTHON" "$MOCK_BIN/python3" ;;
  *) exit 99 ;;
esac
''')
        config = self.home / ".tmux.conf"
        config.write_bytes(b"keep existing")
        self.run_setup("--apply", "--packages", success=False, external=True)
        self.assertEqual(self.log.read_text().splitlines(), [
            "sudo:apt-get update", "sudo:apt-get install stow python3",
        ])
        self.assertEqual(config.read_bytes(), b"keep existing")
        self.assertEqual(self.zshrc.read_bytes(), self.original)
        self.assertEqual(set(self.home.iterdir()), {self.zshrc, config})

    def test_ubuntu_fails_if_apt_does_not_make_prerequisites_available(self):
        self.set_distro("ID=ubuntu\n")
        self.hide_commands({"stow"})
        self.mock_package_install()
        result = self.run_setup("--apply", command="packages", success=False, external=True)
        self.assertIn(b"still missing on PATH: stow.", result.stderr)
        self.assertEqual(self.log.read_text().splitlines(), [
            "sudo:apt-get update", "sudo:apt-get install stow",
        ])
        self.assert_untouched()

    def test_unknown_distro_refuses_packages_but_allows_config_only(self):
        self.set_distro("ID=other\n")
        result = self.run_setup("--apply", "--packages", success=False)
        self.assertIn(b"Automatic package installation supports Arch and Ubuntu", result.stderr)
        self.assert_untouched()
        self.run_setup("--apply")
        self.assertTrue((self.home / ".gitconfig").is_file())

    def test_conflicts_stop_before_packages_or_config_writes(self):
        config = self.home / ".tmux.conf"
        config.write_bytes(b"keep existing")
        self.run_setup("--apply", "--packages", success=False)
        self.assertEqual(config.read_bytes(), b"keep existing")
        self.assertEqual(self.zshrc.read_bytes(), self.original)
        self.assertEqual(set(self.home.iterdir()), {self.zshrc, config})

    def test_invalid_zsh_markers_stop_before_linking_or_packages(self):
        self.zshrc.write_bytes(b"# >>> dotfiles v3 >>>\n")
        self.run_setup("--apply", "--packages", success=False)
        self.assertEqual(set(self.home.iterdir()), {self.zshrc})

    def test_invalid_git_markers_stop_before_linking_or_packages(self):
        for name in (".gitconfig", ".gitignore"):
            with self.subTest(name=name):
                target = self.home / name
                original = b"# >>> dotfiles v3 >>>\n"
                target.write_bytes(original)
                self.run_setup("--apply", "--packages", success=False)
                self.assertEqual(target.read_bytes(), original)
                self.assertEqual(self.zshrc.read_bytes(), self.original)
                self.assertEqual(set(self.home.iterdir()), {self.zshrc, target})
                target.unlink()

    def test_backup_directory_is_forwarded_to_all_updates(self):
        backups = self.base / "backups"
        backups.mkdir()
        config = self.home / ".gitconfig"
        ignore = self.home / ".gitignore"
        originals = {self.zshrc: self.original, config: b"# private preferences\n",
                     ignore: b"private-pattern"}
        for path, content in originals.items():
            path.write_bytes(content)
        self.run_setup("--apply", "--backup-dir", str(backups))
        self.assertEqual(len(list(backups.iterdir())), 3)
        for path, content in originals.items():
            saved = list(backups.glob(path.name + ".v3-backup-*"))
            self.assertEqual(len(saved), 1)
            self.assertEqual(saved[0].read_bytes(), content)
            self.assertEqual(saved[0].stat().st_mode & 0o777, 0o600)
        self.assertEqual(list(self.home.glob("*.v3-backup-*")), [])
        self.assertEqual(list(self.home.glob("*.v3-update-*")), [])

    def test_clone_collisions_stop_before_packages_or_config_writes(self):
        targets = (
            (self.home / ".tmux/plugins/tpm", "TPM"),
            (self.home / ".oh-my-zsh", "Oh My Zsh"),
            (self.home / ".oh-my-zsh/custom/plugins/zsh-autosuggestions", "zsh-autosuggestions"),
            (self.home / ".oh-my-zsh/custom/plugins/zsh-syntax-highlighting", "zsh-syntax-highlighting"),
        )
        for target, description in targets:
            for directory in (False, True):
                with self.subTest(target=target.relative_to(self.home), directory=directory):
                    target.parent.mkdir(parents=True, exist_ok=True)
                    omz_git = self.home / ".oh-my-zsh/.git"
                    if target.is_relative_to(self.home / ".oh-my-zsh/custom"):
                        omz_git.mkdir()
                    if directory:
                        target.mkdir()
                        preserved = target / "keep"
                    else:
                        preserved = target
                    preserved.write_bytes(b"unmanaged bytes")
                    before = set(self.home.rglob("*"))
                    result = self.run_setup("--apply", "--packages", success=False)
                    self.assertIn(f"{description} target already exists".encode(), result.stderr)
                    self.assertEqual(preserved.read_bytes(), b"unmanaged bytes")
                    self.assertEqual(self.zshrc.read_bytes(), self.original)
                    self.assertEqual(set(self.home.rglob("*")), before)
                    if directory:
                        preserved.unlink()
                        target.rmdir()
                    else:
                        target.unlink()
                    if omz_git.exists():
                        omz_git.rmdir()
                    parent = target.parent
                    while parent != self.home:
                        parent.rmdir()
                        parent = parent.parent

    def test_zsh_custom_inside_repository_stops_before_packages_or_writes(self):
        self.env["ZSH_CUSTOM"] = str(ROOT / "stow/zsh")
        self.run_setup("--apply", "--packages", success=False)
        self.assertEqual(self.zshrc.read_bytes(), self.original)
        self.assertEqual(set(self.home.iterdir()), {self.zshrc})

    def test_invalid_arguments_do_not_write_or_install(self):
        cases = (
            ("install", ("--apply", "--unknown")),
            ("install", ("--backup-dir",)),
            ("install", ("--packages", "private-argument")),
            ("packages", ("--apply", "--extra")),
            ("packages", ("--packages",)),
            ("stow", ("--apply", "--extra")),
            ("update-zshrc", ("--apply", "--unknown")),
            ("update-zshrc", ("--file",)),
            ("update-block", ("--apply", "--unknown")),
            ("unknown", ("--apply",)),
        )
        for command, args in cases:
            with self.subTest(command=command, args=args):
                self.run_setup(*args, command=command, success=False)
                self.assertEqual(self.zshrc.read_bytes(), self.original)
                self.assertEqual(set(self.home.iterdir()), {self.zshrc})

    def test_existing_git_checkouts_are_untouched(self):
        targets = (
            self.home / ".tmux/plugins/tpm",
            self.home / ".oh-my-zsh",
            self.home / ".oh-my-zsh/custom/plugins/zsh-autosuggestions",
            self.home / ".oh-my-zsh/custom/plugins/zsh-syntax-highlighting",
        )
        for target in targets:
            (target / ".git").mkdir(parents=True)
            (target / ".git/HEAD").write_bytes(b"ref: refs/heads/local\n")
            (target / "local-file").write_bytes(b"local changes\n")
        before = {path: path.read_bytes() for path in self.home.rglob("*") if path.is_file()}
        entries = set(self.home.rglob("*"))
        self.mock_package_install()
        self.run_setup("--apply", command="packages", external=True)
        self.assertEqual(set(self.home.rglob("*")), entries)
        self.assertEqual(
            {path: path.read_bytes() for path in self.home.rglob("*") if path.is_file()}, before,
        )
        self.assertEqual(len(self.log.read_text().splitlines()), 3)
        self.assertTrue(all(line.startswith("sudo:pacman -S --needed ")
                            for line in self.log.read_text().splitlines()))

    def test_apply_package_clones_hide_success_diagnostics(self):
        self.mock_package_install()
        self.mock_clone(success=True)
        result = self.run_setup("--apply", "--packages", external=True)
        self.assertEqual(result.stdout.count(b"Would clone TPM."), 1)
        self.assertLess(result.stdout.index(b"Would clone TPM."), result.stdout.index(b"Installing TPM."))
        calls = self.log.read_text().splitlines()
        clones = [call for call in calls if call.startswith("git:")]
        self.assertEqual(len(clones), 4)
        expected_urls = (
            "https://github.com/tmux-plugins/tpm.git",
            "https://github.com/ohmyzsh/ohmyzsh.git",
            "https://github.com/zsh-users/zsh-autosuggestions.git",
            "https://github.com/zsh-users/zsh-syntax-highlighting.git",
        )
        for call, url in zip(clones, expected_urls):
            self.assertTrue(call.startswith(f"git:clone --quiet --depth 1 -- {url} "))
        self.assertNotIn(b"Clone output:", result.stdout)
        self.assertNotIn(b"Clone diagnostic:", result.stderr)
        self.assertTrue((self.home / ".tmux/plugins/tpm/.git").is_dir())
        self.assertTrue((self.home / ".oh-my-zsh/.git").is_dir())
        self.assertEqual(self.zshrc.read_bytes().count(b"# >>> dotfiles v3 >>>"), 1)

    def test_apply_package_clones_hide_failure_diagnostics(self):
        self.mock_package_install()
        self.mock_clone(success=False)
        result = self.run_setup("--apply", "--packages", success=False, external=True)
        self.assertIn(b"Could not clone TPM", result.stderr)
        calls = self.log.read_text().splitlines()
        self.assertEqual(len([call for call in calls if call.startswith("git:")]), 1)
        self.assertEqual(self.zshrc.read_bytes(), self.original)
        self.assertEqual(set(self.home.iterdir()), {self.zshrc})
        self.assertNotIn(b"Clone output:", result.stdout)
        self.assertNotIn(b"Clone diagnostic:", result.stderr)

    def test_missing_git_block_commands_stop_before_any_write(self):
        self.hide_git_block_commands()
        for args in ((), ("--apply",)):
            with self.subTest(args=args):
                result = self.run_setup(*args, success=False)
                self.assertIn(b"needs missing packages: git-delta nano", result.stderr)
                self.assertIn(b"--allow-missing-deps", result.stderr)
                self.assert_untouched()

    def test_allow_missing_deps_writes_git_block_with_warning(self):
        self.hide_git_block_commands()
        result = self.run_setup("--apply", "--allow-missing-deps")
        self.assertIn(b"continuing because of --allow-missing-deps", result.stderr)
        self.assertTrue((self.home / ".gitconfig").read_bytes().startswith(b"# >>> dotfiles v3 >>>"))

    def test_package_preview_accepts_missing_git_block_commands(self):
        self.hide_git_block_commands()
        result = self.run_setup("--packages")
        self.assertIn(b"the package stage installs them: git-delta nano", result.stdout)
        installs = [line for line in result.stdout.splitlines()
                    if line.startswith(b"==> Would install Arch packages:")]
        packages = set(b" ".join(installs).split())
        for package in GIT_BLOCK_COMMANDS.values():
            self.assertIn(package.encode(), packages)
        self.assert_untouched()

    def run_package_stage_without_git_block_commands(self, installs):
        self.hide_git_block_commands()
        create = "".join(
            f'printf "#!/bin/sh\\n" > "$MOCK_BIN/{name}"; chmod +x "$MOCK_BIN/{name}"\n'
            for name in GIT_BLOCK_COMMANDS
        ) if installs else ""
        self.mock_command("sudo", 'printf "sudo:%s\\n" "$*" >> "$MOCK_LOG"\n' + create)
        self.mock_clone(success=True)
        return self.run_setup("--apply", "--packages", success=installs, external=True)

    def test_package_stage_provides_git_block_commands(self):
        self.run_package_stage_without_git_block_commands(installs=True)
        config = (self.home / ".gitconfig").read_bytes()
        self.assertTrue(config.startswith(b"# >>> dotfiles v3 >>>"))

    def test_git_block_commands_still_missing_after_package_stage_stop_writes(self):
        result = self.run_package_stage_without_git_block_commands(installs=False)
        self.assertIn(b"needs missing packages: git-delta nano", result.stderr)
        self.assertFalse((self.home / ".gitconfig").exists())
        self.assertFalse((self.home / ".tmux.conf").exists())
        self.assertEqual(self.zshrc.read_bytes(), self.original)

    def test_fresh_home_gets_starter_only_on_apply(self):
        self.zshrc.unlink()
        preview = self.run_setup("--packages")
        self.assertIn(b"Would create the file with its starter", preview.stdout)
        self.assertFalse(self.zshrc.exists())

        self.mock_package_install()
        self.mock_clone(success=True)
        self.run_setup("--apply", "--packages", external=True)
        starter = (ROOT / "templates/zshrc-starter").read_bytes()
        installed = self.zshrc.read_bytes()
        self.assertTrue(installed.startswith(starter + b"# >>> dotfiles v3 >>>\n"))
        self.assertEqual(self.zshrc.stat().st_mode & 0o777, 0o600)

        self.log.unlink()
        self.run_setup("--apply")
        self.assertEqual(self.zshrc.read_bytes(), installed)
        self.assertEqual(list(self.home.glob(".zshrc.v3-backup-*")), [])

    @unittest.skipUnless(shutil.which("zsh"), "Zsh is required")
    def test_fresh_shell_loads_only_installed_integrations(self):
        self.zshrc.unlink()
        self.run_setup("--apply")
        config = self.home / ".oh-my-zsh"
        plugin = config / "custom/plugins/zsh-autosuggestions"
        plugin.mkdir(parents=True)
        (plugin / "zsh-autosuggestions.plugin.zsh").touch()
        (config / "oh-my-zsh.sh").write_text('print -r -- "omz:${(j:,:)plugins}"\n')
        self.mock_command("fzf", """[[ "$*" == --zsh ]] || exit 1
printf 'print -r -- fzf:loaded\\n'
""")
        self.mock_command("zoxide", """[[ "$*" == 'init zsh' ]] || exit 1
printf 'print -r -- zoxide:loaded\\n'
""")
        env = dict(self.env, ZDOTDIR=str(self.home))
        zsh = shutil.which("zsh")
        result = subprocess.run([zsh, "-di", "-c", "alias .."], env=env,
                                check=True, capture_output=True, timeout=10)
        self.assertEqual(result.stdout.splitlines(), [
            b"omz:zsh-autosuggestions", b"fzf:loaded", b"zoxide:loaded", b"..='cd ..'",
        ])

        # Use an empty PATH to test startup without any optional executables.
        (config / "oh-my-zsh.sh").unlink()
        env["PATH"] = str(self.home / "empty-path")
        result = subprocess.run([zsh, "-di", "-c", "alias .."], env=env,
                                check=True, capture_output=True, timeout=10)
        self.assertEqual(result.stdout.splitlines(), [b"..='cd ..'"])
        self.assertEqual(result.stderr, b"")

    @unittest.skipUnless(shutil.which("zsh"), "Zsh is required")
    def test_fresh_shell_adds_local_bin_once_without_reordering_path(self):
        self.zshrc.unlink()
        self.run_setup("--apply")
        local_bin = self.home / ".local/bin"
        local_bin.mkdir(parents=True)
        probe = local_bin / "v3-local-path-probe"
        probe.write_text("#!/bin/sh\nexit 0\n")
        probe.chmod(0o700)
        existing = str(self.home / "other bin")
        command = 'source "$HOME/.zshrc"; print -r -- "$PATH"; command -v v3-local-path-probe'
        for inherited, expected in (
            (existing, os.pathsep.join((existing, str(local_bin)))),
            (os.pathsep.join((str(local_bin), existing)), os.pathsep.join((str(local_bin), existing))),
        ):
            with self.subTest(inherited=inherited):
                env = dict(self.env, ZDOTDIR=str(self.home), PATH=inherited)
                result = subprocess.run([shutil.which("zsh"), "-di", "-c", command],
                                        env=env, check=True, capture_output=True,
                                        text=True, timeout=10)
                self.assertEqual(result.stdout.splitlines(), [expected, str(probe)])

    def test_apply_and_reapply_only_touch_temporary_home(self):
        self.run_setup("--apply")
        self.assertTrue(self.zshrc.read_bytes().startswith(self.original))
        self.assertNotIn(b"oh-my-zsh.sh", self.zshrc.read_bytes())
        self.assertNotIn(b".local/bin", self.zshrc.read_bytes())
        self.assertEqual(self.zshrc.read_bytes().count(b"# >>> dotfiles v3 >>>"), 1)
        self.assertEqual(
            (self.home / ".config/alacritty/alacritty.toml").resolve(),
            ROOT / "stow/alacritty/.config/alacritty/alacritty.toml",
        )
        self.assertFalse((self.home / ".tmux").is_symlink())
        self.assertFalse((self.home / ".config").is_symlink())
        self.assertFalse((self.home / ".config/zed").exists())
        self.assertFalse((self.home / ".config/gnome-xdg-terminals.list").exists())
        before = self.zshrc.read_bytes()
        self.run_setup("--apply")
        self.assertEqual(self.zshrc.read_bytes(), before)
        self.assertEqual(len(list(self.home.glob(".zshrc.v3-backup-*"))), 1)


if __name__ == "__main__":
    unittest.main()
