# Set up Arch or Ubuntu

Start here, from the repository root:

```sh
bash setup.sh
```

1. Answer the questions. Each one defaults to No.
2. Read the preview. Nothing has changed yet.
3. If Stow reports a conflict, back up and move aside only the files it names,
   then rerun setup.
4. Type `y` to apply.

Then open a new terminal and run `zsh`. Setup never changes your login shell.

## Contents

- [Before you start](#before-you-start)
- [Move existing v3 links](#move-existing-v3-links)
- [What setup asks](#what-setup-asks)
- [What you get](#what-you-get)
- [Key bindings](#key-bindings)
- [Rules for manual Stow commands](#rules-for-manual-stow-commands)
- [Set up without prompts](#set-up-without-prompts)
- [Link configs by hand](#link-configs-by-hand)
- [Optional apps](#optional-apps)
- [Private Git settings](#private-git-settings)
- [Zsh startup file](#zsh-startup-file)
- [GNOME preferences](#gnome-preferences)
- [Undo a setup](#undo-a-setup)
- [Requirements](#requirements)
- [How managed-block updates work](#how-managed-block-updates-work)
- [Run the tests](#run-the-tests)

## Before you start

- **Arch:** install Stow first with `sudo pacman -S stow`.
- **Ubuntu 24.04 LTS:** enable the Universe repository. Setup offers to install
  `stow` and `python3` if they are missing.
- **Ubuntu derivatives:** setup treats a system as Ubuntu when `/etc/os-release`
  lists `ubuntu` in `ID_LIKE`. It needs the same package names.
- **Ubuntu with Zed or Herdr App:** install the apps yourself and put them on
  `PATH` before you choose their configs.

## Move existing v3 links

Run these commands from the same checkout you used to link v3. Don't edit
app settings or run another setup while the links are being replaced:

```sh
bash setup.sh migrate-links          # preview
bash setup.sh migrate-links --apply  # relink
```

The migration only replaces file symlinks that point to the old v3 package
path for that file in this checkout. It works even when the old path no longer
exists. It leaves regular files, links to other checkouts, and directory
symlinks alone. It doesn't create links for packages you have not linked.

If you used Stow without `--no-folding` and it linked a directory, back up
the directory's local state before you unlink it and run setup again.
If Stow still reports a conflict, inspect the path before moving it aside.
The managed Zsh and Git block markers stay the same.

## What setup asks

- **Base setup.** Installs packages and plugins, links the base configs, and
  updates the Zsh and Git blocks.
- **Herdr App and Core.** Links the desktop app config. On Arch, it installs
  missing binaries from the AUR with `yay` or `paru`.
- **Zed.** Links Zed settings and keymap. On Arch, it also installs `zed` and
  `adwaita-fonts`.
- **GNOME preferences.** Backs up `/org/gnome/`, then imports the preferences.
  Run it from a GNOME desktop terminal.
- **GNOME terminal list.** Links the Alacritty entry used by
  `xdg-terminal-exec` in GNOME. This doesn't import preferences.

The GNOME import replaces your custom shortcuts and enabled extension list.
On Ubuntu GNOME, skip it unless you want to replace Ubuntu's extension list.

Setup never overwrites an existing config and never moves app state.

## What you get

| Directory | Contents |
| --- | --- |
| `stow/alacritty/` | Gruvbox Dark, Meslo font, audio bell, XDG terminal list |
| `stow/zsh/` | Shared `~/.config/zsh/v3.zsh`. Your `.zshrc` stays private |
| `stow/tmux/` | Layout, key bindings, plugins, and status helpers |
| `stow/herdr-tui/` | Herdr TUI: Ctrl+s bindings, Gruvbox, lazygit popup |
| `stow/yazi/` | Opens files in Zed and Markdown in Lectio |
| `stow/herdr-app/` | Optional. Herdr App keymap, Gruvbox theme, Pi sidebar |
| `stow/zed/` | Optional. Zed settings and keymap |
| `desktop/gnome/` | dconf preferences and a separate terminal Stow package |
| `templates/` | Managed Git and Zsh blocks, plus private override examples |

The repository does not store machine-specific worktree paths, Git identity,
signing keys, API tokens, VPN or cloud settings, or extension credentials.
It has no wallpaper, avatar, app history, or full dconf dump.

### Shell aliases

The shared Zsh fragment adds these only when you have no alias or function
with the same name:

| Name | Runs | Needs |
| --- | --- | --- |
| `ls` | `eza -lh --group-directories-first --icons=auto` | `eza` |
| `lt` | `eza --tree --level=2 --long --icons --git` | `eza` |
| `cat` | `bat`, or `batcat` on Ubuntu | `bat` |
| `..`, `...`, `....` | `cd` up one, two, or three directories | |
| `y` | Yazi, then `cd` to the directory you quit in | `yazi` |

The fragment does not start Oh My Zsh, `fzf`, or `zoxide`. Your `.zshrc` does.

## Key bindings

tmux, Herdr TUI, and Herdr App share the Ctrl+s prefix. Press Ctrl+s, release,
then press the key. Don't run tmux inside Herdr unless you give one of them a
different prefix.

| Key after Ctrl+s | tmux | Herdr TUI | Herdr App |
| --- | --- | --- | --- |
| `-` | Split down | Split down | Split down |
| `h` | Split right | Split right | Split right |
| `,` | Rename window | Rename tab | Rename tab |
| `g` | lazygit popup | lazygit popup | lazygit tab |
| `o` | Session picker (sessionx) | Workspace picker | Picker |
| `r` | Reload config | Reload config | |
| Arrows | Move between panes | Move between panes | Move between panes |

tmux plugins add more:

- Ctrl+s then `I` installs the plugins in the tmux config through TPM.
- Ctrl+s then `S` saves the session and Ctrl+s then `R` restores it
  (tmux-resurrect). tmux-continuum saves every 15 minutes and restores on start.
- tmux-thumbs copies hints, including Jira keys, emails, and agent resume
  commands, to the clipboard with `wl-copy`.

Other bindings:

- Herdr App: Ctrl+Shift+L opens the layout picker. Ctrl+Shift+P opens the
  command palette. Ctrl+s then `?` shows help.
- Zed: Ctrl+Alt+O opens a recent project.

The full lists are in `stow/tmux/.tmux.conf`,
`stow/herdr-tui/.config/herdr/config.toml`, and
`stow/herdr-app/.config/herdr-app/keys.json`.

## Rules for manual Stow commands

Setup applies these rules itself. Follow them when you run Stow yourself.

1. **Always pass `--no-folding`.** Without it, Stow links whole directories such
   as `~/.tmux`, `~/.config/herdr`, and `~/.config/yazi`. Apps then write plugins,
   sessions, and private state into this checkout.
2. **Never pass `--adopt`.** It copies your existing host files into Git.
3. **Move aside only the files Stow names.** Back them up outside the checkout
   first. Don't delete whole config directories.
4. **Name the packages you want.** The shared packages are under `stow/`.
   The GNOME terminal package has its own Stow root at `desktop/gnome/`.

## Set up without prompts

Every command previews by default. Add `--apply` to make changes.

```sh
bash setup.sh install             # links plus Zsh and Git blocks
bash setup.sh install --packages  # same, plus packages and plugins
bash setup.sh packages            # packages and plugins only
bash setup.sh stow                # base config links only
bash setup.sh --help              # all commands
```

1. Run the preview.
2. Resolve any conflicts it reports.
3. Run the same command again with `--apply`.

`install --apply --packages` runs in this order:

1. Installs missing Ubuntu prerequisites.
2. Checks config conflicts.
3. Installs packages and clones plugins.
4. Links configs.
5. Updates the `~/.zshrc`, `~/.gitconfig`, and `~/.gitignore` blocks.

What the package stage does:

- On Arch it runs `sudo pacman -S --needed`. On Ubuntu it runs
  `sudo apt-get install`. Both package managers may still ask you to confirm.
- It adds no repositories. It refreshes APT only when a prerequisite is missing.
- On Ubuntu it skips Yazi, lazygit, and MesloLGS Nerd Font Mono. Install them
  separately if you want them.
- It clones TPM, Oh My Zsh, zsh-autosuggestions, and zsh-syntax-highlighting
  from GitHub. It does not run the Oh My Zsh installer.
- It leaves existing plugin checkouts alone. It stops before installing the
  remaining packages if a plugin path holds something other than a Git
  checkout, or points inside this repository.
- It hides clone errors and reports a generic message, so private paths stay
  out of the output.

Things to know:

- On Ubuntu without Stow, `install --packages` shows only the package plan.
  It can't check config links until Stow is installed.
- `packages` skips the config conflict check.
- Neither `install` nor `packages` imports GNOME preferences.
- Config-only commands and previews never install prerequisites.

### The delta and nano check

The Git block sets `delta` as the pager and as the `git add -p` diff filter,
and `nano` as the editor. Without delta, `git add -p` fails in a color terminal.

- Without `--packages`, preview and apply both stop if `delta` or `nano` is not
  on `PATH`. They stop before any link or config write.
- With `--packages`, setup checks again after the package stage and stops before
  linking if either tool is still missing.
- If you override the pager and editor in your private `~/.gitconfig`, pass
  `--allow-missing-deps` to write the block anyway.

## Link configs by hand

Run these commands from the repository root. The first previews and the second
links the base configs only. GNOME and the Zsh and Git blocks are separate
steps.

```sh
stow --no-folding -d stow -n -v -t "$HOME" alacritty zsh tmux herdr-tui yazi
stow --no-folding -d stow -v -t "$HOME" alacritty zsh tmux herdr-tui yazi
```

Existing Alacritty, XDG terminal, tmux, Herdr, and Yazi files may conflict.
Follow the [Stow rules](#rules-for-manual-stow-commands) before you apply.

If you linked the old `herdr` package from this checkout, preview and apply
with `herdr-tui` alone to replace the old symlink. Herdr still reads
`~/.config/herdr/config.toml`.

Then set up tmux plugins:

1. If you skipped `--packages`, clone TPM to `~/.tmux/plugins/tpm`.
2. Start tmux and press Ctrl+s then `I`.

Without the plugins, tmux skips TPM and the full theme and status modules are
missing.

For private Zsh or tmux overrides, copy the templates in `templates/examples/` to
`~/.zshrc.local` and `~/.tmux.local.conf`. Keep them outside the repository.

## Optional apps

### Herdr App

Herdr App is the desktop app. It is separate from the Herdr TUI. This config was
checked with Herdr App 0.1.18 and needs the default config directory
(`~/.config`).

Use guided setup, or install Herdr App and Herdr Core yourself and run:

```sh
stow --no-folding -d stow -n -v -t "$HOME" herdr-app   # preview
stow --no-folding -d stow -v -t "$HOME" herdr-app      # apply
```

Herdr App writes changes through the settings link into this checkout.
Review the diff before you commit, especially after you set a worktree
directory. Sessions, caches, UI state, and other mods stay local.

To use the Pi sidebar, choose `main-pi` in the layout picker (Ctrl+Shift+L).
It shows live subagent counts when a separate Pi extension publishes the
`pi.subagents` terminal label. The dotfiles don't install that extension.
Without it, the panel shows the normal agent list.

The `main-pi` layout and `agents-pi` mod are modified copies of `main` and
`agents` from [Herdr App v0.1.18](https://github.com/herdrdev/herdr-app/tree/v0.1.18/defaults).
The layout selects the Pi mod and changes pane styling. The mod adds the
subagent badge and keeps the parent marked as working while the count is active.
The badge code is in `main.js` because Herdr rejects relative imports outside
the mod directory. See the upstream [Apache 2.0 license](../licenses/herdr-app/LICENSE).

### Zed

Use guided setup, or on Arch install `zed` and `adwaita-fonts` and run:

```sh
stow --no-folding -d stow -n -v -t "$HOME" zed   # preview
stow --no-folding -d stow -v -t "$HOME" zed      # apply
```

Stow links only `settings.json` and `keymap.json`. Edits you make in Zed change
this checkout, so review the diff before you commit.

## Private Git settings

The installer does not link `~/.gitconfig` or `~/.gitignore`. It adds one
marked block from `git/gitconfig` and `git/gitignore` to the top of each file.

1. Put your identity, signing key, and overrides **after** the
   `# <<< dotfiles v3 <<<` line in `~/.gitconfig`:

   ```gitconfig
   [user]
       name = YOUR_NAME
       email = YOUR_EMAIL
       signingkey = YOUR_GPG_KEY_ID
   ```

2. Set up your signing key before you commit. The block turns on commit signing.
   On a machine without a key, add `[commit]` with `gpgsign = false` after the
   block.

Why after the block: Git uses the last value it reads, so your settings
override the shared ones. Later ignore rules also override shared patterns.

Notes:

- If a file is missing, the installer creates it with mode 0600.
- There is no `.gitconfig.local` include.
- `git config --global` writes to your private `~/.gitconfig`, not the checkout.
- Git may write keys inside the block when they share a section with it. The
  next `--apply` rewrites the block and keeps a backup, so move those settings
  below the block.
- If an older setup linked these files, replace the links with real files first.
  The updater refuses symlinks.

To update only the Git blocks:

```sh
bash setup.sh update-block --file "$HOME/.gitconfig" \
  --block templates/git/gitconfig --position prepend
bash setup.sh update-block --file "$HOME/.gitignore" \
  --block templates/git/gitignore --position prepend
# Add --apply to each command after you review the previews.
```

These commands skip the delta and nano check. Install `git-delta` and `nano`
first, or override the pager and editor in your private file.

## Zsh startup file

`install --apply` handles `~/.zshrc` in one of two ways:

- **No `~/.zshrc`.** It creates one with mode 0600 from the
  [starter](../templates/zshrc-starter). The starter loads Oh My Zsh with the Robby
  Russell theme, plus autosuggestions and syntax highlighting if installed. It
  turns on `fzf` and `zoxide` when available. It adds `~/.local/bin` to the end
  of `PATH` if missing.
- **Existing `~/.zshrc`.** It adds or refreshes only the marked block that loads
  the shared fragment. Everything outside the block stays as it was.

To update only the Zsh block:

```sh
bash setup.sh update-zshrc          # preview
bash setup.sh update-zshrc --apply  # write
```

Pass `--starter` to create the file from the starter when it is missing.
Open a new shell to load the changes.

## GNOME preferences

`desktop/gnome/settings.ini` sets appearance, input, windows and workspaces,
keyboard shortcuts, the default terminal, and enabled extensions. The
preferences come from GNOME 51. Super+Enter and the default terminal open
Alacritty. Super+Shift+Enter opens Herdr App if installed.

To link the GNOME terminal list without importing preferences:

```sh
bash setup.sh gnome-terminal          # preview
bash setup.sh gnome-terminal --apply  # link
```

The shared `alacritty` package links the generic XDG terminal list.
The GNOME terminal package links only `gnome-xdg-terminals.list`.

The import replaces your custom shortcut list and enabled extension list. It
leaves wallpaper, monitors, credentials, and other settings alone.

It turns on these extensions but does not install them:

- `focus-changer@heartmire`
- `clipboard-history@alexsaveau.dev`
- `appindicatorsupport@rgcjonas.gmail.com`

Install compatible versions yourself. Extension settings are not exported.

To import by hand:

1. Back up outside the repository:

   ```sh
   (umask 077; dconf dump /org/gnome/ > "$HOME/gnome-before-v3.ini")
   ```

2. Import:

   ```sh
   dconf load / < desktop/gnome/settings.ini
   ```

To restore, load your backup. For a guided setup, use the
`~/.dotfiles-gnome-before-v3.*` path that setup printed.

```sh
dconf load /org/gnome/ < "$HOME/gnome-before-v3.ini"
```

The restore resets the keys in the backup but leaves keys the backup doesn't
contain. Keep backups private because they can hold machine-specific data.

## Undo a setup

1. Unlink the configs you linked:

   ```sh
   stow --no-folding -d stow -D -v -t "$HOME" alacritty zsh tmux herdr-tui yazi
   stow --no-folding -d stow -D -v -t "$HOME" herdr-app zed  # if you linked them
   stow --no-folding -d desktop/gnome -D -v -t "$HOME" terminal  # if linked
   ```

2. Remove the marked blocks from `~/.zshrc`, `~/.gitconfig`, and `~/.gitignore`,
   or restore a backup you've reviewed. Backups are named like
   `.zshrc.v3-backup-*` and `.gitconfig.v3-backup-*`.
3. Restore GNOME from your backup, as shown in
   [GNOME preferences](#gnome-preferences).

Packages and plugin checkouts stay installed. Remove them with your package
manager if you want.

## Requirements

Linking a config doesn't install the app. Only `--apply --packages` or
`packages --apply` installs anything.

Required:

- Bash, GNU coreutils and grep, GNU Stow, Zsh, Alacritty, tmux, and Git 2.38 or
  later.
- `nano`, `git-delta`, and GnuPG for the Git block, plus a signing key unless
  you turn signing off.
- util-linux `flock` to update managed blocks. Previews don't need it.

Per app:

- **Alacritty:** MesloLGS Nerd Font Mono, `paplay` (`libpulse` on Arch,
  `pulseaudio-utils` on Ubuntu), and the freedesktop sound theme. Blur needs
  compositor support.
- **tmux plugins:** TPM. The plugins need `fzf`, `zoxide`, `lazygit`,
  `wl-clipboard`, and Rust with Cargo for tmux-thumbs. The extended-keys option
  needs a tmux version that supports it.
- **Yazi:** `zed` and `lectio` on `PATH`. The package stage installs Yazi on Arch
  only.
- **Herdr TUI:** install it yourself. Update it with `herdr update`. The popup
  needs `lazygit`.
- **Zsh extras (optional):** `eza`, `bat` (`batcat` on Ubuntu), `yazi`, and
  `fd` (`fdfind` from `fd-find` on Ubuntu). The starter skips `fzf` integration
  if `fzf --zsh` isn't supported.
- **GNOME:** `dconf` and Alacritty.
- **Tests:** Python 3.9 or later, or 3.11 or later for TOML checks. GNOME schema
  tests need `python-gobject` on Arch.

App-specific notes:

- Only `yazi.toml` is linked for Yazi. Plugins and themes stay local.
- Only `config.toml` is linked for Herdr TUI, because Herdr keeps sockets, logs,
  and session state in the same directory. The config sets
  `onboarding = false` so the first launch doesn't rewrite the linked file.
  `herdr config reset-keys` would rewrite it.
- The Alacritty theme colors are in the main config, so Ubuntu's Alacritty 0.13
  works. If an earlier v3 setup left a broken link at
  `~/.config/alacritty/theme/gruvbox-dark.toml`, delete it.

## How managed-block updates work

This section is for maintenance. You don't need it to set up a machine.

### Block placement

```sh
bash setup.sh update-block --file TARGET --block BODYFILE \
  --position append --backup-dir BACKUP_DIR   # preview; add --apply to write
```

- `--file` and `--block` are required. `--position` defaults to `append`.
- `prepend` puts the block before everything when no markers exist. `append`
  adds a newline first if needed.
- An existing marker pair is replaced where it is, whatever the position.
- `--initial-file FILE` supplies the content to put before the block when the
  target doesn't exist. `update-zshrc --starter` passes the starter this way.
- CRLF markers are accepted. Body files must not contain marker lines.
- Every byte outside the block is preserved. Repeated runs change nothing.
- Symlinks, broken or duplicate markers, and targets inside this checkout are
  refused.
- The updater never prints config contents or target paths.

### Backups

- On a real change, the updater writes a uniquely named backup with mode 0600.
  The new file keeps the original's permission mode.
- Backups go beside each target by default.
- `--backup-dir DIR` on `install`, `update-zshrc`, or `update-block` puts them
  in one directory instead. The directory must already exist, must not be a
  symlink, must be outside the checkout, and must be on the same filesystem as
  the targets. A directory on another filesystem fails before any write.
- Backups contain private data. Never commit them.

```sh
bash setup.sh install --backup-dir "$HOME/private-backups"          # preview
bash setup.sh install --backup-dir "$HOME/private-backups" --apply
```

### Atomic writes

- `--apply` takes a nonblocking `flock` on the target's parent directory. Two
  updater runs on the same directory can't overlap. No lock file is left behind.
- The updater builds the new file from a private snapshot and refuses if it
  sees the target change before writing.
- It swaps the new file in with one atomic rename. On Arch it uses GNU `mv`
  with `--exchange`, `--no-copy`, and `--update=none-fail`. Ubuntu 24.04's `mv`
  lacks those flags, so it uses Python 3 and Linux `renameat2` instead.
- For a missing target, the rename fails if the file appears in the meantime.

### Limits

- The lock doesn't stop editors, and the installer as a whole is not a
  transaction. Earlier package and link steps are not rolled back.
- An edit made during the final write can be detected only after the swap. The
  replaced file is kept in a 0600 backup, and the updater exits nonzero with a
  recovery warning. It never restores over the target automatically. Check the
  target and backups yourself before you retry.
- SIGKILL or power loss skips cleanup. The replaced file stays recoverable, but
  it may keep its original permissions. Tighten them before you keep it.
- No running shell picks up changes. Open a new one.

## Run the tests

None of these write to your live configs.

```sh
python3 -m unittest discover -s tests -v
for script in setup.sh scripts/*.sh distro/*/*.sh; do bash -n "$script"; done
zsh -n stow/zsh/.config/zsh/v3.zsh
bash -n stow/tmux/.tmux/scripts/rename-window.sh
bash -n stow/tmux/.tmux/scripts/ram_progress.sh
alacritty migrate --dry-run --config-file="$PWD/stow/alacritty/.config/alacritty/alacritty.toml"
git diff --check
```

The tests mock package managers. They never install packages or clone plugins.
They cover:

- **Block updater:** privacy, append, prepend, in-place replacement, backups and
  permissions, cross-filesystem refusal, repeated runs, concurrent edits, and
  refusal cases.
- **Git blocks:** rendering with a fake private identity and overrides.
- **Setup:** preview-only runs, conflict checks, the delta and nano check with a
  filtered `PATH`, existing plugin checkouts, clone error privacy, and both
  distro package plans.
- **Zsh:** fresh startup in a temporary home with and without optional tools,
  and the `y` function.
- **Configs:** package linking, Alacritty, Yazi, and Herdr TOML, isolated tmux
  loading, Zed linking and unlinking, `herdr config check` when Herdr is
  installed, and GNOME schema checks when PyGObject is available.
