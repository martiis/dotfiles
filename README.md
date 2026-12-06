# Dotfiles

## Start here: v3 on Arch or Ubuntu

On Arch, install GNU Stow first with `sudo pacman -S stow`. On Ubuntu 24.04
LTS, enable the Universe repository if needed. Setup offers to install
`stow` and `python3` if either is missing.

From the repository root, run:

```sh
bash v3/setup.sh
```

GNOME is optional. On Ubuntu, install Zed or Herdr App and Core separately
before choosing their configs in guided setup.

1. **Choose what you want.** Pick the base setup, Herdr App and Core, Zed, or
   GNOME preferences. Each is a separate choice. Press Enter to skip.
2. **Read the preview.** No configs have changed yet. If Stow finds a conflict,
   back up and move aside only the files it names, then rerun setup.
3. **Confirm to apply.** The script installs and configures only what you chose.
   If you chose GNOME, it saves a private backup before replacing your custom
   shortcuts and enabled extension list.

For non-interactive commands, run `bash v3/setup.sh --help`.

## v3 safety notes

- **Manual Stow commands need `--no-folding`.** Use it when linking, restowing,
  or unlinking v3 packages. Otherwise apps can write private state into this
  checkout. The setup script already supplies it.
- **Keep private Git settings outside the managed blocks.** Put your identity,
  signing keys, and overrides after the block in `~/.gitconfig`. The installer
  updates blocks in `~/.gitconfig` and `~/.gitignore`; it does not link the files.
- **Backups go beside each target by default.** To use a different directory,
  pass `--backup-dir DIR` to `bash v3/setup.sh install`. Use an existing,
  non-symlink directory outside the checkout on the same filesystem.

See the [v3 guide](v3/README.md) for requirements, manual linking commands, and
how to restore backups.

## Use v1 or v2 instead

- **v1:** Arch Linux with Hyprland.
- **v2:** Omarchy.

1. **Open the repository.** If you haven't cloned it yet:

   ```sh
   git clone https://github.com/martiis/dotfiles.git
   cd dotfiles
   ```

2. **Install GNU Stow** if it is missing. On Arch, run `sudo pacman -S stow`.
3. **Preview specific packages.** This example uses v2. For v1, use `-d v1`
   and package directories such as `hyprland`, `kitty`, and `waybar`.

   ```sh
   stow -d v2 -n -v -t "$HOME" omarchy starship
   ```

4. **Back up and move aside any conflicting files.** Run the same command
   without `-n` to create the links. Don't link packages from different
   versions if they manage the same files.

### Update or remove links

```sh
stow -d v2 -R -v -t "$HOME" omarchy starship  # restow
stow -d v2 -D -v -t "$HOME" omarchy starship  # unlink
```

Add `-n` to preview either command. Use `-t /path/to/home` to target a different
home directory.

### Link the standard v2 packages together

Run `./v2/stow.sh` only if you want all five packages it selects: `waybar`,
`starship`, `alacritty`, `omarchy`, and `hyprland`. It targets `~` and replaces
conflicting files or directories after saving timestamped `.bak-*` copies.
