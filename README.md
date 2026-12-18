# Dotfiles

Use the shared dotfiles on Arch Linux or Ubuntu 24.04 LTS. GNOME preferences
and the GNOME terminal list are separate choices. The standalone Hyprland
setup is still in [`v1/`](#standalone-hyprland-setup).

```sh
git clone https://github.com/martiis/dotfiles.git
cd dotfiles
bash setup.sh
```

On Arch, install GNU Stow first with `sudo pacman -S stow`. On Ubuntu, setup
can install it for you. See the [setup guide](docs/setup.md) for what the
installer changes and how to undo it.

## Move existing v3 links

If you already linked v3 from this checkout, preview the link migration before
running setup:

```sh
bash setup.sh migrate-links
bash setup.sh migrate-links --apply
```

The migration moves only existing file links. It doesn't install packages,
import GNOME preferences, or change the managed blocks in your startup files.
See the [migration limits](docs/setup.md#move-existing-v3-links).

## Repository layout

| Path | Contents |
| --- | --- |
| `stow/` | Shared app packages for GNU Stow |
| `distro/` | Base package lists for Arch and Ubuntu |
| `desktop/gnome/` | dconf settings and the GNOME terminal list |
| `templates/` | Managed Git and Zsh blocks, plus local examples |
| `scripts/`, `tests/` | Installer helpers and tests |

## Standalone Hyprland setup

The standalone Arch configs in `v1/` are not part of `setup.sh`. Use the
shared terminal config or the legacy Kitty config, and review `v1/` for
session dependencies before using it. To preview selected packages:

```sh
stow --no-folding -d v1 -n -v -t "$HOME" hyprland kitty waybar
```

Back up and move aside any conflicting files, then rerun without `-n` to link.
Use `-R` to restow or `-D` to unlink. Add `-n` to preview either operation.
Some legacy and shared packages manage the same paths. Do not link both for
those paths.
