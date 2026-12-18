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

## v1: Arch Linux with Hyprland

To link selected packages, preview first:

```sh
stow -d v1 -n -v -t "$HOME" hyprland kitty waybar
```

Back up and move aside any conflicting files, then rerun without `-n` to link.
Use `-R` to restow or `-D` to unlink. Add `-n` to preview either operation.

`v1/stow.sh` links every v1 package and backs up conflicts to `.bak-*` copies.
Run it only if you want all of them.
