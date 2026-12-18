import os
import shutil
from pathlib import Path
import subprocess
import tempfile
import unittest


CONFIG = Path(__file__).resolve().parents[1] / "desktop/hyprland/session/.config/hypr/hyprland.lua"


@unittest.skipUnless(shutil.which("lua"), "Lua is required")
class HyprlandBordersTests(unittest.TestCase):
    def run_config(self, content=None, xdg=True, local=False):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            env = {**os.environ, "HOME": directory, "XDG_CONFIG_HOME": str(home / "config")}
            env.pop("XDG_STATE_HOME", None)
            state = home / ".local/state"
            if xdg:
                state = home / "state"
                env["XDG_STATE_HOME"] = str(state)
            if content is not None:
                borders = state / "dotfiles-theme/current/borders"
                borders.parent.mkdir(parents=True)
                borders.write_text(content)
            if local:
                path = home / "config/hypr/local.lua"
                path.parent.mkdir(parents=True)
                path.write_text('print("local-last")\n')
            harness = r'''
local function noop(...) return {} end
local function proxy()
    return setmetatable({}, {__index = function() return proxy() end, __call = noop})
end
hl = proxy()
hl.config = function(config)
    local col = config.general.col
    print(col.active_border.colors[1], col.active_border.colors[2], col.inactive_border)
end
assert(loadfile(arg[1]))()
'''
            return subprocess.run(["lua", "-", str(CONFIG)], input=harness, text=True,
                                  capture_output=True, env=env, check=True).stdout.splitlines()

    def test_valid_borders_and_local_override_order(self):
        self.assertEqual(self.run_config("aabbccdd\n12345678\nABCDEF01\n", local=True),
                         ["rgba(aabbccdd)\trgba(12345678)\trgba(ABCDEF01)", "local-last"])

    def test_invalid_or_missing_borders_use_defaults(self):
        for content in (None, "12345678\n12345678\nxyzxyzxy\n", "1234567\n12345678\n12345678\n", "12345678\n12345678\n", "12345678\n12345678\n12345678\nextra\n"):
            with self.subTest(content=content):
                self.assertEqual(self.run_config(content), ["rgba(cba6f7ee)\trgba(89b4faee)\trgba(595959aa)"])

    def test_default_state_directory(self):
        self.assertEqual(self.run_config("11223344\n55667788\n99aabbcc\n", xdg=False),
                         ["rgba(11223344)\trgba(55667788)\trgba(99aabbcc)"])


if __name__ == "__main__":
    unittest.main()
