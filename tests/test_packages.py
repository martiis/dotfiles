import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

try:
    import tomllib
except ImportError:
    tomllib = None

ROOT = Path(__file__).resolve().parents[1]


class PackageTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("stow"), "GNU Stow is required")
    def test_packages_link_only_into_temporary_home_and_can_be_unlinked(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            env = dict(os.environ, HOME=directory)
            command = ["stow", "--no-folding", "-d", str(ROOT / "stow"), "-t", str(target)]
            packages = ["alacritty", "zsh", "tmux", "herdr-tui", "yazi"]
            subprocess.run(command + packages, env=env, check=True, capture_output=True)
            expected = {
                ".config/alacritty/alacritty.toml": "alacritty",
                ".config/xdg-terminals.list": "alacritty",
                ".config/zsh/v3.zsh": "zsh",
                ".tmux.conf": "tmux",
                ".tmux/scripts/rename-window.sh": "tmux",
                ".tmux/scripts/ram_progress.sh": "tmux",
                ".config/herdr/config.toml": "herdr-tui",
                ".config/yazi/yazi.toml": "yazi",
            }
            for relative, package in expected.items():
                self.assertEqual((target / relative).resolve(), ROOT / "stow" / package / relative)
            self.assertFalse((target / ".tmux").is_symlink())
            self.assertFalse((target / ".config").is_symlink())
            self.assertFalse((target / ".config/alacritty").is_symlink())
            # Herdr writes sockets, logs, and session state beside its config.
            self.assertFalse((target / ".config/herdr").is_symlink())
            self.assertFalse((target / ".config/yazi").is_symlink())
            self.assertFalse((target / ".config/gnome-xdg-terminals.list").exists())
            self.assertFalse((target / ".zshrc").exists())
            self.assertFalse((target / ".gitconfig").exists())
            self.assertFalse((target / ".gitignore").exists())
            subprocess.run(command + ["-D"] + packages, env=env, check=True, capture_output=True)
            for relative in expected:
                self.assertFalse((target / relative).exists())
                self.assertFalse((target / relative).is_symlink())

    @unittest.skipIf(tomllib is None, "Python 3.11+ is required for TOML validation")
    def test_alacritty_config_has_gruvbox_colors_and_uses_external_audio(self):
        directory = ROOT / "stow/alacritty/.config/alacritty"
        config = tomllib.loads((directory / "alacritty.toml").read_text())
        self.assertEqual(config["colors"]["primary"]["background"], "#282828")
        self.assertEqual(config["env"]["TERM"], "xterm-256color")
        self.assertEqual(config["bell"]["command"]["program"], "paplay")
        self.assertEqual((directory.parent / "xdg-terminals.list").read_text(), "Alacritty.desktop\n")
        self.assertEqual((ROOT / "desktop/gnome/terminal/.config/gnome-xdg-terminals.list").read_text(), "Alacritty.desktop\n")

    @unittest.skipIf(tomllib is None, "Python 3.11+ is required for TOML validation")
    def test_herdr_config_keeps_tmux_prefix_and_skips_onboarding(self):
        config = tomllib.loads((ROOT / "stow/herdr-tui/.config/herdr/config.toml").read_text())
        self.assertIs(config["onboarding"], False)
        self.assertEqual(config["keys"]["prefix"], "ctrl+s")
        self.assertEqual(config["theme"]["name"], "gruvbox")
        self.assertEqual(config["keys"]["command"][0]["command"], "lazygit")
        self.assertEqual(sorted(p.name for p in (ROOT / "stow/herdr-tui/.config/herdr").iterdir()),
                         ["config.toml"])

    @unittest.skipIf(tomllib is None, "Python 3.11+ is required for TOML validation")
    def test_yazi_openers_and_markdown_rules(self):
        config = tomllib.loads((ROOT / "stow/yazi/.config/yazi/yazi.toml").read_text())
        self.assertEqual(config["opener"]["edit"][0]["run"], "zed %s")
        lectio = config["opener"]["lectio"][0]
        self.assertEqual(lectio["run"], "lectio --term %s")
        self.assertIs(lectio["block"], True)
        self.assertFalse(lectio.get("orphan", False))
        self.assertEqual(config["open"]["prepend_rules"], [
            {"url": "*.md", "use": ["lectio", "edit"]},
            {"mime": "text/markdown", "use": ["lectio", "edit"]},
        ])
        self.assertEqual(sorted(p.name for p in (ROOT / "stow/yazi/.config/yazi").iterdir()),
                         ["yazi.toml"])

    @unittest.skipUnless(shutil.which("stow"), "GNU Stow is required")
    def test_optional_zed_package_links_only_preferences(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            env = dict(os.environ, HOME=directory)
            command = ["stow", "--no-folding", "-d", str(ROOT / "stow"), "-t", directory]
            subprocess.run(command + ["zed"], env=env, check=True, capture_output=True)
            zed = target / ".config/zed"
            self.assertFalse(zed.is_symlink())
            self.assertEqual(sorted(p.name for p in zed.iterdir()),
                             ["keymap.json", "settings.json"])
            for name in ("keymap.json", "settings.json"):
                self.assertEqual((zed / name).resolve(), ROOT / "stow/zed/.config/zed" / name)
            settings = json.loads((zed / "settings.json").read_text())
            self.assertEqual(settings["base_keymap"], "JetBrains")
            keymap = json.loads((zed / "keymap.json").read_text())
            self.assertEqual(keymap[0]["bindings"]["ctrl-alt-o"], "projects::OpenRecent")
            local_file = zed / "local-state"
            local_file.touch()
            subprocess.run(command + ["-D", "zed"], env=env, check=True, capture_output=True)
            self.assertEqual(list(zed.iterdir()), [local_file])

    @unittest.skipUnless(shutil.which("stow"), "GNU Stow is required")
    def test_optional_herdr_app_links_files_without_folding_state_directories(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            app = target / ".config/herdr-app"
            source = ROOT / "stow/herdr-app/.config/herdr-app"
            env = dict(os.environ, HOME=directory)
            command = ["stow", "--no-folding", "-d", str(ROOT / "stow"), "-t", directory]
            expected = {
                "keys.json", "settings.json", "themes/gruvbox.json", "layouts/main-pi.json",
                "mods/agents-pi/main.js", "mods/agents-pi/mod.json",
            }
            subprocess.run(command + ["herdr-app"], env=env, check=True, capture_output=True)
            self.assertEqual(
                {p.relative_to(app).as_posix() for p in app.rglob("*") if p.is_file()},
                expected,
            )
            for relative in expected:
                linked = app / relative
                self.assertTrue(linked.is_symlink())
                self.assertEqual(linked.resolve(), source / relative)
                for parent in linked.parents:
                    if parent == target:
                        break
                    self.assertFalse(parent.is_symlink())
                if linked.suffix == ".json":
                    json.loads(linked.read_text())

            state = app / "layouts/.state/main-pi.json"
            state.parent.mkdir()
            state.write_text("{}\n")
            view = app / "view.json"
            view.write_text("{}\n")
            subprocess.run(command + ["-D", "herdr-app"], env=env, check=True, capture_output=True)
            self.assertEqual({p for p in app.rglob("*") if p.is_file()}, {state, view})
            self.assertTrue(all(not (app / relative).is_symlink() for relative in expected))

    @unittest.skipUnless(shutil.which("herdr"), "Herdr is required")
    def test_herdr_accepts_config_from_temporary_config_home(self):
        with tempfile.TemporaryDirectory() as directory:
            config_home = Path(directory)
            (config_home / "herdr").mkdir()
            shutil.copy(ROOT / "stow/herdr-tui/.config/herdr/config.toml", config_home / "herdr")
            env = dict(os.environ, HOME=directory, XDG_CONFIG_HOME=directory)
            result = subprocess.run(["herdr", "config", "check"], env=env,
                                    capture_output=True, text=True, timeout=10)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("config: ok", result.stdout + result.stderr)

    @unittest.skipUnless(shutil.which("tmux"), "tmux is required")
    def test_tmux_config_loads_in_isolated_server_without_plugins(self):
        with tempfile.TemporaryDirectory() as directory:
            env = dict(os.environ, HOME=directory, TMUX="")
            socket = str(Path(directory) / "tmux.sock")
            command = ["tmux", "-S", socket]
            def run(*args):
                return subprocess.run(
                    command + list(args), env=env, check=True,
                    capture_output=True, text=True, timeout=10,
                ).stdout.strip()
            try:
                run("-f", "/dev/null", "new-session", "-d", "-s", "v3check")
                run("source-file", str(ROOT / "stow/tmux" / ".tmux.conf"))
                self.assertEqual(run("show-options", "-gv", "prefix"), "C-s")
                self.assertEqual(run("show-options", "-gv", "status"), "2")
                self.assertEqual(run("show-options", "-gv", "mouse"), "on")
            finally:
                subprocess.run(command + ["kill-server"], env=env, capture_output=True)

    def test_no_copied_zshrc_or_absolute_home_paths(self):
        self.assertFalse((ROOT / "stow/zsh" / ".zshrc").exists())
        self.assertNotIn(b"/" + b"home/", (ROOT / "setup.sh").read_bytes())
        for area in ("scripts", "stow", "templates", "desktop", "distro", "docs", "tests"):
            for path in (ROOT / area).rglob("*"):
                if path.is_file() and "__pycache__" not in path.parts:
                    if b"/" + b"home/" in path.read_bytes():
                        self.fail(f"Absolute home path in {path.relative_to(ROOT)}")


if __name__ == "__main__":
    unittest.main()
