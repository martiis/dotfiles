# Dotfiles

Use the shared dotfiles on Arch Linux or Ubuntu 24.04 LTS. GNOME preferences
and the GNOME terminal list are separate choices. On Arch, you can also
[set up Hyprland](docs/hyprland.md) without changing your GNOME session.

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
| `desktop/hyprland/` | Optional Hyprland session and companion configs |
| `templates/` | Managed Git and Zsh blocks, plus local examples |
| `scripts/`, `tests/` | Installer helpers and tests |

The old `v1/` Hyprland setup remains as a reference. Don't link it alongside
the current Hyprland package. Both manage some of the same paths.
