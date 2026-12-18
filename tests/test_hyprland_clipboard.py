import os
import shutil
from pathlib import Path
import subprocess
import tempfile
import unittest


CONFIG = Path(__file__).resolve().parents[1] / "desktop/hyprland/session/.config/hypr/hyprland.lua"


@unittest.skipUnless(shutil.which("lua"), "Lua is required")
class ClipboardTest(unittest.TestCase):
    def run_selection(self, selection, wofi_status=0, decode_status=0):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            bin_dir = root / "bin"
            bin_dir.mkdir()
            scripts = {
                "wofi": 'printf "%s" "$SELECTION"; exit "$WOFI_STATUS"',
                "cliphist": 'if [ "$1" = list ]; then printf "entry\\n"; else cat >/dev/null; printf "\\001\\000\\002"; exit "$DECODE_STATUS"; fi',
                "wl-copy": 'cat > "$HOME/copied"',
            }
            for name, script in scripts.items():
                path = bin_dir / name
                path.write_text("#!/bin/sh\n" + script + "\n")
                path.chmod(0o755)
            helper = root / ".local/bin/dotfiles-theme"
            helper.parent.mkdir(parents=True)
            helper.write_text('#!/bin/sh\n[ "$1" = wofi ] || exit 2\nshift\nexec wofi "$@"\n')
            helper.chmod(0o755)
            env = dict(os.environ, HOME=directory, XDG_CONFIG_HOME=str(root / "config"),
                       PATH=f"{bin_dir}:/usr/bin:/bin", SELECTION=selection,
                       WOFI_STATUS=str(wofi_status), DECODE_STATUS=str(decode_status), TMPDIR=directory)
            stub = '''
local noop = setmetatable({}, {__index = function(t, k) return t end, __call = function() end})
hl = setmetatable({dsp = setmetatable({exec_cmd = function(command) return command end}, {__index = function() return noop end}),
  bind = function(key, command) if key == "SUPER + SHIFT + V" then print(command) end end},
  {__index = function() return noop end})
dofile(arg[1])
'''
            command = subprocess.check_output(["lua", "-e", stub, str(CONFIG)], env=env, text=True).strip()
            subprocess.run(["sh", "-c", command], env=env, check=False)
            copied = root / "copied"
            result = copied.read_bytes() if copied.exists() else None
            self.assertEqual([], list(root.glob("tmp.*")))
            return result

    def test_cancel_and_empty_selection_preserve_clipboard(self):
        for selection, status in [("", 1), ("", 0)]:
            with self.subTest(status=status):
                self.assertIsNone(self.run_selection(selection, wofi_status=status))

    def test_selection_copies_binary(self):
        self.assertEqual(b"\x01\x00\x02", self.run_selection("1 entry"))

    def test_decode_failure_preserves_clipboard(self):
        self.assertIsNone(self.run_selection("1 entry", decode_status=1))


if __name__ == "__main__":
    unittest.main()
