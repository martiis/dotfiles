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

The package step installs [Flea](https://github.com/thisisgm/flea) for your user
if it isn't already installed and sets it as the default for opening folders.
Super+E opens your home folder with that default. The setup doesn't uninstall
Nautilus or change Open/Save dialogs. Use `flea --update` to update Flea.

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
| Super+Shift+Space | Open System Actions, including Theme and Wallpaper |
| Super+/ | Open the searchable Hyprland shortcut guide |
| Super+backtick | Open the workspace map |
| Super+N | Toggle the notification center |
| Super+L | Lock the screen |
| Super+M | Open the power menu. Choose Logout to return to the login screen. |

System Actions lists Suspend, Log Out, Restart, and Shut Down directly. Each
asks for confirmation before running. Night Light offers a temporary warm
setting at 3700 K, an off setting, and Resume schedule. The temporary settings
last until the next scheduled change or until you resume the schedule.

Press Super+/ or click the Arch logo to open the shortcut guide. Search by key,
action, or group. Use the arrow keys to browse shortcuts without selecting
section headers. Esc closes the guide. It never runs shortcut actions.

Waybar shows audio input and screen-sharing indicators only while they are
active. The shortcut guide, Quick Settings, and the workspace map use Quickshell.
Install it through the Hyprland package setup above. Press Super+backtick to
toggle the workspace map.

The Wi-Fi picker uses NetworkManager. On a fresh setup, it needs a running
`NetworkManager.service`.

To go back, select GNOME at your next login.

## Choose a theme

Press Super+Shift+Space, then choose **Theme**. Catppuccin offers Latte,
Frappé, Macchiato, and Mocha. Gruvbox offers light and dark palettes in soft,
medium, and hard contrast. Choose Gruvbox Light or Gruvbox Dark for medium
contrast. Mocha is the default until you choose another theme.

To keep the same desktop background across theme changes and logins, choose
**Wallpaper** in System Actions. Choose **Use theme wallpaper** to clear the
override.

After updating the checkout, run `bash setup.sh hyprland --apply` to link new
session files. Start a fresh Hyprland session to use the updated startup rules.
You can also switch from a terminal:

```sh
~/.local/bin/dotfiles-theme set gruvbox-light-hard
~/.local/bin/dotfiles-theme current  # prints gruvbox-light-hard
~/.local/bin/dotfiles-theme set mocha
```

Waybar, notifications, and window borders refresh when you switch. Wofi,
Quick Settings, and the lock screen read the palette when they open. The lock
screen uses the desktop wallpaper behind a centered clock and password field.
The volume and brightness overlay and the Tailscale tray icon pick up the
change the next time their services start.

Super+Enter opens Alacritty with the selected terminal colors. The Wi-Fi and
Bluetooth pickers and System Monitor use that terminal too. System Monitor
copies your btop preferences into a temporary config so it can use terminal
colors. Changes made inside that btop session do not persist. To use your
usual terminal settings instead, run `alacritty` directly.

New tmux servers load the palette from the shared tmux config. In an existing
server, use your tmux reload binding or run `tmux source-file ~/.tmux.conf`.
Run `dotfiles-herdr` for the themed Herdr TUI. Yazi can use terminal colors;
its own themes and plugins stay under your control.

For exact colors in Herdr App or Zed, select the generated theme once in the
app's theme picker: `dotfiles` in Herdr App or `Dotfiles` in Zed. Reopen the
app if it still shows the previous colors. Existing custom files named
`themes/dotfiles.json` take precedence. Without the opt-in, Herdr App keeps
its Gruvbox theme and the shared Zed config uses Gruvbox Light or Dark.

The picker also sets the account's light or dark preference. Apps such as
Nautilus and browsers can follow that preference without adopting the palette.
Browser profiles are not modified. To refresh desktop colors without changing
the wallpaper, run `dotfiles-theme set "$(dotfiles-theme current)" --reapply`.

## Keep machine settings local

The shared monitor rule uses each display's preferred mode and automatic
placement and scale. Add display, GPU, and other machine-specific settings to
`~/.config/hypr/local.lua`. Setup doesn't create or link that file. Keep
private variables and VPN settings out of the checkout.

The bundled wallpapers are linked under `~/.config/hypr/wallpapers/`.
Hyprlock uses the blue-hour observatory image if it cannot find the selected
wallpaper.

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
