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
| Super+Shift+Space | Open System Actions for power profiles, Keep Awake, Wi-Fi, Bluetooth, System Monitor, theme, wallpaper, Night Light, and session power actions |
| Super+/ | Open the searchable Hyprland shortcut guide |
| Super+N | Toggle the notification center |
| Super+L | Lock the screen |
| Super+M | Open the power menu. Choose Logout to return to the login screen. |

System Actions lists Suspend, Log Out, Restart, and Shut Down directly. Each
asks for confirmation before running. Night Light offers a temporary warm
setting at 3700 K, an off setting, and Resume schedule. The temporary settings
last until the next scheduled change or until you resume the schedule.

Click the Arch logo for a read-only, searchable list of shortcuts. Waybar shows
audio input and screen-sharing indicators only while they are active.

The Wi-Fi picker uses NetworkManager. On a fresh setup, it needs a running
`NetworkManager.service`.

To go back, select GNOME at your next login.

## Choose a theme

The shared theme controls Waybar, Wofi, including System Actions, and
Hyprpaper. Mocha is the default. Open System Actions with Super+Shift+Space and
select Theme to choose Mocha or Gruvbox. The choice persists across sessions.
Select Wallpaper to choose an override that persists across theme changes and
logins. Select Use theme wallpaper to clear the override.

After updating the checkout, run `bash setup.sh hyprland --apply` to relink the
session files, then start a fresh Hyprland session. To switch back, use the
Theme menu or run `~/.local/bin/dotfiles-theme set mocha`. Use `set gruvbox`
to select Gruvbox from the command line. Quick Settings, notifications, the
lock screen, and the terminal are not controlled by this theme.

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
