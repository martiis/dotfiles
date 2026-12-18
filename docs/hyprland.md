# Set up Hyprland on Arch

The Hyprland setup is separate from the shared dotfiles and GNOME preferences.
It targets Hyprland 0.57.2 and uses its Lua config format. Setup never changes
your active session or the desktop you select at login.

## Preview and link

Run these commands from the dotfiles checkout. Install GNU Stow first if it
is missing.

```sh
bash setup.sh hyprland --packages          # preview packages and links
bash setup.sh hyprland --packages --apply  # install packages and link configs
```

Omit `--packages` if you already have the dependencies and only want the
links. See [the Arch package list](../distro/arch/hyprland.sh) for the apps
used by the session. This command doesn't link your shared Alacritty settings.
Use [the base setup](setup.md#set-up-without-prompts) for those.

If Stow reports a conflict, inspect only the paths it names. Remove dangling
links into the old `v1/` directory. Back up other conflicting files before
moving them aside. Leave entire config directories in place.

Before logging out, verify the linked config from your existing session:

```sh
Hyprland --verify-config --config "$HOME/.config/hypr/hyprland.lua"
```

If the verifier reports `config ok`, select Hyprland at the login screen.
Check that the bar, application launcher, and lock screen work before relying
on the session.

| Shortcut | Action |
| --- | --- |
| Super+Enter | Open Alacritty |
| Super+Shift+Enter | Open Herdr App if installed |
| Super+Space | Open the application launcher |
| Super+Shift+Space | Open System Actions for power profiles, Keep Awake, Wi-Fi, Bluetooth, and session power actions |
| Super+L | Lock the screen |
| Super+M | Open the power menu. Choose Logout to return to the login screen. |

The Wi-Fi picker uses NetworkManager. On a fresh setup, it needs a running
`NetworkManager.service`.

To go back, select GNOME at your next login.

## Keep machine settings local

The shared monitor rule uses each display's preferred mode and automatic
placement and scale. Add display, GPU, and other machine-specific settings to
`~/.config/hypr/local.lua`. Setup doesn't create or link that file. Keep
private variables and VPN settings out of the checkout.

The bundled wallpapers are linked under `~/.config/hypr/wallpapers/`.
Hyprpaper and Hyprlock each pick an image from that directory.

## Unlink the session configs

Preview first. If the planned unlinks look right, rerun without `-n`:

```sh
stow --no-folding -d desktop/hyprland -t "$HOME" -D -n -v session
```

This leaves installed packages, GNOME preferences, shared dotfiles, and
`local.lua` in place.

## Code entry points

- [`setup.sh`](../setup.sh) dispatches the Hyprland command to
  [`scripts/hyprland.sh`](../scripts/hyprland.sh).
- [`tests/test_hyprland_setup.py`](../tests/test_hyprland_setup.py) checks link
  previews and writes in temporary homes.
