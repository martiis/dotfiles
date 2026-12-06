# Dotfiles

Run this from the repository root to set up v3:

```sh
bash v3/setup.sh
```

Setup asks what you want, shows a preview, and changes nothing until you
confirm. Read the [v3 guide](v3/README.md) before your first run.

## Pick a version

| Version | For | Guide |
| --- | --- | --- |
| v3 | Arch Linux or Ubuntu 24.04 LTS, with optional GNOME | [v3/README.md](v3/README.md) |
| v2 | Omarchy | [v2 below](#v2-omarchy) |
| v1 | Arch Linux with Hyprland | [v1 below](#v1-arch-linux-with-hyprland) |

Use one version per machine. Packages from different versions can manage the
same files.

## Get the repository

```sh
git clone https://github.com/martiis/dotfiles.git
cd dotfiles
```

Every version links configs with GNU Stow. On Arch, install it with
`sudo pacman -S stow`. On Ubuntu, v3 setup offers to install it for you.

## v2: Omarchy

Packages: `alacritty`, `hyprland`, `omarchy`, `starship`, `tmux`, `waybar`.

1. Preview the packages you want:

   ```sh
   stow -d v2 -n -v -t "$HOME" omarchy starship
   ```

2. Back up and move aside any file the preview reports as a conflict.
3. Run the same command without `-n` to create the links.

To restow or unlink later, swap `-n` for `-R` or `-D`. Add `-n` again to
preview either one.

### v2 scripts

These scripts change files without a preview. Run `install.sh` from inside
`v2/` because it calls the other scripts by relative path.

- `stow.sh` links `waybar`, `starship`, `alacritty`, `omarchy`, and `hyprland`.
  It moves conflicting files to timestamped `.bak-*` copies first.
- `packages.sh` installs packages with `yay --noconfirm` and plugins, then
  rewrites the `plugins=(...)` line and adds aliases in `~/.zshrc`.
- `override.sh` adds a `source` line for `override-master.conf` to the end of
  `~/.config/hypr/hyprland.conf`. It fails if that file is missing.
- `install.sh` runs `packages.sh`, `stow.sh`, and `override.sh` in that order.

## v1: Arch Linux with Hyprland

Use the same Stow commands as v2, with `-d v1`:

```sh
stow -d v1 -n -v -t "$HOME" hyprland kitty waybar
```

`v1/stow.sh` links every v1 package and backs up conflicts to `.bak-*` copies.
Run it only if you want all of them.
