# Working on these dotfiles

Run checks from the repository root:

```sh
python3 -m unittest discover -s tests -v
git diff --check
```

See the [setup guide](docs/setup.md#run-the-tests) for shell and application
checks. Use the [Hyprland guide](docs/hyprland.md#preview-and-link) to preview
Stow links and check the linked config.

- Edit the source in this checkout. Before testing a live config, check that
  its path resolves to the source you changed.
- When adding a desktop tool, check both the package list and session startup.
  A tool that runs on this machine should also work after a fresh setup.
- Match existing desktop panels' palette, typography, spacing, and dismissal
  behavior. Reuse shared theme files so panels stay consistent.
- Measure slow desktop interactions before and after a fix. Avoid blocking
  reads before a popup draws, and limit animation changes to the affected UI.
- Keep secrets, VPN credentials, and machine-specific settings out of the
  public checkout. Use the documented [local Hyprland config](docs/hyprland.md#keep-machine-settings-local)
  for display and GPU overrides.
