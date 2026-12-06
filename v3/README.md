# v3 on Arch and Ubuntu

Alacritty, Zsh, tmux, Herdr, Yazi, and Git configs for Arch Linux and Ubuntu
24.04 LTS. The package installer also recognizes Ubuntu derivatives that list
`ubuntu` in `ID_LIKE` in `/etc/os-release`. They need the same package names.
The optional GNOME preferences come from GNOME 51. The base setup does not
require GNOME. v1 and v2 remain unchanged.

## Contents

| Directory | Purpose |
| --- | --- |
| `alacritty/` | Stow package: Gruvbox Dark, Meslo font, audio bell, XDG terminal preferences |
| `zsh/` | Stow package: portable additions in `~/.config/zsh/v3.zsh`; no copy of a personal `.zshrc` |
| `tmux/` | Stow package: current layout, bindings, plugin declarations, RAM/rename helpers |
| `herdr/` | Stow package for Herdr TUI: `config.toml`, Ctrl+s bindings, Gruvbox, lazygit popup |
| `herdr-app/` | Optional Stow package for the desktop app: preferences, keymap, Gruvbox theme, and Pi sidebar |
| `yazi/` | Stow package: Zed editor and Lectio TUI for Markdown; no plugins or state |
| `zed/` | Optional Stow package: editor settings and keymap only; link separately |
| `git/` | Non-stowed templates for managed blocks in private `~/.gitconfig` and `~/.gitignore` |
| `gnome/` | Selected dconf preferences and shortcuts; **not a Stow package** |
| `setup.sh` | Guided setup and non-interactive commands |
| `.scripts/` | Internal helpers for packages, linking, and config updates |
| `examples/` | Private-override templates; **not Stow packages** |
| `tests/` | Tests using temporary files and an isolated tmux server |

Machine-specific worktree locations, Git identity/signing-key values, API tokens,
VPN/cloud settings, and extension credentials are not captured.
No wallpaper, avatar, application history, or full dconf dump is included.

## Dependencies

Install only what you use. Nothing installs automatically: linking alone does
not install applications or plugins. Explicit `--apply --packages` (or
`bash v3/setup.sh packages --apply`) opts into system packages and plugin clones.

- Core: Bash, GNU coreutils/grep, GNU Stow, Zsh, Alacritty, tmux, and Git.
  The config uses CSI-u extended keys on tmux versions that support that option.
- Managed-block updates need util-linux `flock` and atomic rename support on
  the target filesystem. On Arch the updater uses GNU `mv` with `--exchange`,
  `--no-copy`, and `--update=none-fail`. On Ubuntu 24.04, it uses Python 3 and
  Linux `renameat2` because the shipped GNU `mv` lacks those flags. Preview
  does not need Python or the atomic rename flags.
- Tests: Python 3.9+ (3.11+ for TOML validation).
- Alacritty: MesloLGS Nerd Font Mono, `paplay` (`libpulse` on Arch,
  `pulseaudio-utils` on Ubuntu), and the freedesktop sound theme.
  The Gruvbox Dark colors are in the main config so that Ubuntu's Alacritty
  0.13 does not need the newer theme import syntax. If an earlier v3 setup
  left a dangling link at `~/.config/alacritty/theme/gruvbox-dark.toml`, you can
  remove that link. Blur depends on compositor support.
- Git 2.38+ (for `merge.conflictstyle=zdiff3` and `rebase.updateRefs`): `nano`,
  `git-delta`, GnuPG and a configured signing key. The installer
  refuses to write the Git block while `delta` or `nano` is missing (see below).
- Yazi: the opt-in package stage installs it on Arch. On Ubuntu, install it
  separately. Its openers need `zed` and `lectio` on `PATH`. The Markdown opener
  runs `lectio --term` in Yazi's terminal and waits for it to exit. Only
  `yazi.toml` is linked; plugins, themes, and other local files stay outside
  the checkout.
- The opt-in package stage includes ripgrep (`rg`).
- Optional Zsh additions: `eza`, `bat` (named `batcat` on Ubuntu), and `yazi`.
  Ubuntu's `fd-find` package provides `fdfind`. The starter skips `fzf` shell
  integration if the installed version does not support `fzf --zsh`.
  Existing Oh My Zsh, fzf, and zoxide setup is left alone.
- tmux plugins: TPM; its declared plugins require tools such as `fzf`,
  `zoxide`, `lazygit`, `wl-clipboard`, and Rust/Cargo for tmux-thumbs.
  Plugin code is not vendored. The opt-in package stage clones TPM, Oh My Zsh,
  zsh-autosuggestions, and zsh-syntax-highlighting from public GitHub repositories;
  it does not install the plugins declared in the tmux config.
- Herdr TUI: install it yourself (it self-updates with `herdr update`); it is not an
  Arch package, so the package stage does not install it. The popup uses `lazygit`.
  It shares tmux's Ctrl+s prefix, so do not nest tmux inside Herdr without a
  private prefix change. Only `config.toml` is linked: Herdr keeps sockets, logs,
  and session state in the same directory. The config pre-sets `onboarding = false`
  so first launch does not rewrite the linked file; `herdr config reset-keys` would.
- GNOME: `dconf` and Alacritty; the default terminal and terminal shortcut use Alacritty.
- GNOME schema validation tests: Arch's `python-gobject`.

## Non-interactive setup

Start with `bash v3/setup.sh` for [guided setup](#guided-setup). To preview the
base setup without prompts, use one of these commands:

```sh
bash v3/setup.sh install             # preview links and Zsh/Git blocks
bash v3/setup.sh install --packages  # also preview package and plugin installs
bash v3/setup.sh packages            # preview only packages and plugins
bash v3/setup.sh stow                # preview only the base config links
```

Review the preview and resolve any config conflicts before adding `--apply`.
Package managers can still prompt to confirm their transactions.

The installer previews the Stow links, then the managed blocks in `~/.zshrc`,
`~/.gitconfig`, and `~/.gitignore`. With `--packages`, it also previews package
and plugin installs. On Ubuntu without Stow, `install --packages` shows
the package plan only because it cannot check config links yet.
`install --apply --packages` installs missing Ubuntu prerequisites first,
checks for config conflicts, then runs the rest of the package stage before
linking and updating the Zsh and Git blocks.

The shared Git block sets `delta` as pager and `git add -p` diff filter and
`nano` as editor; without delta, `git add -p` fails in a colour terminal. So the
preflight refuses, in preview and apply, when `delta` or `nano` is not on `PATH`,
before any link or config write. With `--packages` the preflight accepts them as
pending, and the runner re-checks after the package stage,
stopping before linking if they are still missing. If you override the pager and
editor in the private part of `~/.gitconfig`, pass `--allow-missing-deps` to
write the block anyway with a warning.

On Arch, install Stow first with `sudo pacman -S stow`. On Ubuntu, enable
Universe if needed. Guided setup asks before running `sudo apt-get update`
and installing any missing prerequisites, `stow` or `python3`. Non-interactive
setup can do this with `install --apply --packages` or `packages --apply`.
Config-only commands and previews never install prerequisites.

The package stage uses interactive `sudo pacman -S --needed` on Arch and
`sudo apt-get install` on Ubuntu. Setup does not add repositories. It refreshes
APT indexes only if a prerequisite is missing. On Ubuntu, install Yazi,
lazygit, and MesloLGS Nerd Font Mono separately if you want to use them.
Setup leaves existing plugin Git checkouts alone. After the prerequisite step,
the base install stops before installing the remaining packages if a plugin
destination is already occupied by something other than a Git checkout or
resolves inside this dotfiles checkout. Setup hides clone diagnostics to avoid
exposing private destination paths. Failures report only a generic description. The package stage clones Oh My Zsh without running
its installer. It does not write shell config or change the login shell.
The `packages` command skips the base installer’s config preflight.
Neither `install` nor `packages` imports GNOME preferences.

The selected enabled-extension IDs are:
- `focus-changer@heartmire`
- `clipboard-history@alexsaveau.dev`
- `appindicatorsupport@rgcjonas.gmail.com`

Install compatible versions separately before restoring extension enablement.
Extension settings/credentials are intentionally not exported.

## Preview and link packages

Run from the repository root. GNOME settings and the Zsh/Git updaters are separate steps.

```sh
stow --no-folding -d v3 -n -v -t "$HOME" alacritty zsh tmux herdr yazi
```

Existing Alacritty, XDG terminal preference, tmux, Herdr, and Yazi files may conflict. Back them up outside the
checkout, inspect the differences, and move only the specific conflicting files
before applying. Never use `--adopt`: it could copy private host files into Git.
Do not delete entire configuration directories or stow every directory in v3.
Always use `--no-folding`: directories such as `~/.tmux`, `~/.config/herdr`, and `~/.config/yazi` must remain local so
plugins and private session state cannot end up inside the checkout.

Git files are **not linked**; keep the existing private files in place and review
the managed-block model below. If an older setup linked them, first migrate them
to real private files outside the checkout; the updater refuses symlinks.

Optional private Zsh/tmux overrides can be created from the templates in
`v3/examples/`. Keep them outside the repository.

After reviewing and resolving conflicts yourself:

```sh
stow --no-folding -d v3 -v -t "$HOME" alacritty zsh tmux herdr yazi
```

If you did not opt into `--packages`, optionally install TPM separately at
`~/.tmux/plugins/tpm`; the opt-in package stage installs it there for you.
Then use prefix + I to install the declared tmux plugins (the prefix here is
Ctrl+s). Those plugins are not installed by the package stage. Without them the
full tmux theme/status modules are unavailable. TPM loading is skipped when absent.

## Guided setup

From the repository root, run `bash v3/setup.sh` in a terminal. Install GNU Stow
first on Arch if you plan to link configs. On Ubuntu, setup offers to install
missing prerequisites before showing the config preview. The prompts default
to No, and you can pick any of these independently:

- Base setup: installs packages and links base configs, including the Herdr TUI.
- Herdr App and Core: links the desktop config. On Arch it installs dependencies
  and uses an existing `yay` or `paru` for missing AUR binaries. On Ubuntu, put
  `herdr-app` and `herdr-core` on `PATH` first.
- Zed: links the settings and keymap. On Arch it also installs `zed` and
  `adwaita-fonts`. On Ubuntu, put `zed` on `PATH` first and install the Adwaita
  Mono font separately if you want to use the configured font.
- GNOME: run from a GNOME desktop terminal. Setup saves `/org/gnome/` to a private
  `~/.dotfiles-gnome-before-v3.*` file before importing the preferences. The import
  replaces the shortcut and enabled extension lists, but installs no extensions.
  On Ubuntu GNOME, skip this unless you want to replace the Ubuntu extension list.

Setup previews config links and asks for confirmation before writing configs.
If Stow reports a conflict, back up and move aside only the named files, then
rerun setup. It does not overwrite existing app configs or move app state.

## Optional Herdr App

Herdr App is separate from the TUI. Use guided setup, or install Herdr App and
Herdr Core yourself and link the config separately.
This package was checked with App 0.1.18. The keymap uses Ctrl+s as a prefix;
Ctrl+s followed by g opens a lazygit tab. The terminal font uses MesloLGS Nerd Font.

Run these from the repository root with the default XDG config directory
(`~/.config`):

```sh
stow --no-folding -d v3 -n -v -t "$HOME" herdr-app   # preview
stow --no-folding -d v3 -v -t "$HOME" herdr-app      # apply after review
stow --no-folding -d v3 -D -v -t "$HOME" herdr-app   # unlink
```

If the preview reports conflicts, back up and move aside only the named files
outside the checkout. Do not use `--adopt` or move the whole config directory.
Keep `--no-folding` on every command. This links individual files and keeps
sessions, caches, UI state, and other mods local. Herdr App 0.1.18 follows
the settings link when it saves. Changes in the app can reach the checkout,
so review the diff before committing, especially after setting a worktree
directory.

Select `main-pi` in the layout picker (Ctrl+Shift+L) to use the Pi sidebar.
It can show live counts when a separate Pi extension publishes the
`pi.subagents` terminal label. The dotfiles do not install that extension.
Without it, the panel still shows the normal agent list.

The `main-pi` layout and `agents-pi` mod are modified copies of the `main`
layout and `agents` mod from [Herdr App v0.1.18](https://github.com/herdrdev/herdr-app/tree/v0.1.18/defaults).
The layout selects the Pi mod and adjusts pane styling. The mod adds the
subagent badge and keeps the parent marked as working while the count is active.
The badge code lives in `main.js` because Herdr rejects relative imports that
resolve outside the local mod directory.
See the upstream [Apache 2.0 license](licenses/herdr-app/LICENSE).

## Optional Zed settings

Use guided setup to install Zed and link its config. To do it manually on Arch,
install `zed` and `adwaita-fonts` for the configured Adwaita Mono font.
From the repository root:

```sh
stow --no-folding -d v3 -n -v -t "$HOME" zed   # preview
stow --no-folding -d v3 -v -t "$HOME" zed      # apply after review
```

If `settings.json` or `keymap.json` already exists, back it up outside the
checkout and move it aside before linking. Do not use `--adopt`. Stow links
only those two files, so the rest of `~/.config/zed` stays local. Edits to the
linked files can change the checkout. Check the diff before committing.

## Private Git files with shared managed blocks

`git/gitconfig` and `git/gitignore` are templates, **not Stow packages**.
The installer prepends one marked block to each real private file:
`~/.gitconfig` and `~/.gitignore`. Existing bytes remain after the block, so
private preferences override shared settings (Git last-value-wins), and later
private ignore rules override shared patterns. A missing file is created with
mode 0600. There is no `.gitconfig.local` include or separate identity file.

Keep identity, signing keys, credentials, and private preferences **outside**
`# >>> dotfiles v3 >>>` / `# <<< dotfiles v3 <<<` in `~/.gitconfig`, after the
block. For example, edit the private file locally and replace these placeholders:

```gitconfig
[user]
    name = YOUR_NAME
    email = YOUR_EMAIL
    signingkey = YOUR_GPG_KEY_ID
```

The baseline enables commit signing; configure your key before committing or
put `[commit]` with `gpgsign = false` after the block on a machine without one.

`git config --global ...` and credential-helper writes now go to the private
`~/.gitconfig`, never the checkout. **Caveat:** Git may edit or insert keys inside
the managed block when it shares a section with that block. The next `--apply`
rewrites that block and keeps a private backup, so move private settings outside
the markers rather than relying on edits within them.

To update only Git, from the repository root:

```sh
bash v3/setup.sh update-block --file "$HOME/.gitconfig" \
  --block v3/git/gitconfig --position prepend
bash v3/setup.sh update-block --file "$HOME/.gitignore" \
  --block v3/git/gitignore --position prepend
# Add --apply to each command after reviewing the previews.
```

These manual commands skip the installer's `delta`/`nano` check; install
`git-delta` and `nano` first or override the pager/editor privately.

## Set up the Zsh startup file

If `~/.zshrc` is missing, `bash v3/setup.sh install --apply` creates it in mode
0600 from the [starter](.scripts/zshrc-starter) and adds the block that loads
the shared fragment. The starter loads Oh My Zsh with the Robby Russell theme and
enables autosuggestions and syntax highlighting if those plugins are installed.
It also enables `fzf` shell integration and `zoxide` when available. The starter
adds `~/.local/bin` at the end of `PATH` if it is missing, so user-installed
tools are available without taking precedence over earlier entries. Start it
with `zsh`; the installer never changes the login shell.

If `~/.zshrc` already exists, the installer only adds or refreshes the marked
block that loads the shared fragment. It preserves all existing bytes outside
the block. It does not copy your existing config into the checkout or change
how it loads Oh My Zsh, `fzf`, or `zoxide`.

The standalone updater writes just the marked block. Pass `--starter` to use
the same starter as the installer when the file is missing.

```sh
bash v3/setup.sh update-zshrc          # preview; no writes
bash v3/setup.sh update-zshrc --apply  # explicit opt-in
```

The updater never prints config contents or target paths. On a real change it
makes a uniquely named `.zshrc.v3-backup-*` file (mode 0600), then atomically
replaces the file while preserving its permission mode. Backups default to beside
the original; the same rules apply to the Git files.
Repeated runs are no-ops. Symlinks, malformed/duplicate markers, and targets
inside this checkout are refused. Backups contain private data: never commit them.

### Generic updater and backup placement

The `update-zshrc` command appends the Zsh source block when no block exists.
Its `--starter` flag passes the bundled starter to the generic updater as
`--initial-file FILE`. The generic updater uses those bytes before the marked
block only when the target does not exist. The Bash-only default is:

```sh
bash v3/setup.sh update-block --file TARGET --block BODYFILE \
  --position append --backup-dir BACKUP_DIR   # preview; add --apply to write
```

`--file` and `--block` are required; `--position` defaults to `append`.
`prepend` inserts the block before all original bytes when no markers exist;
`append` adds a separating newline if necessary. A single existing marker pair
is replaced in place regardless of position. CRLF markers are accepted; body
files must not contain marker lines. Every unmanaged byte is preserved.

`--backup-dir DIR` on `install` or either updater
puts backups in an existing real directory outside the repository instead of
beside each target. It cannot be a symlink and must be on the same filesystem
as the target. For example, after creating and securing your private directory:

```sh
bash v3/setup.sh install --backup-dir "$HOME/private-backups"          # preview
bash v3/setup.sh install --backup-dir "$HOME/private-backups" --apply
```

The installer forwards this option to all three updates. No backup is left beside
a target when a separate backup directory is selected. Backups contain private
data; protect the directory and never commit them. The staging move does not
copy across filesystems, so an incompatible backup directory fails before
publication.

Apply runs take a nonblocking `flock` on the parent directory, serializing
cooperating updater runs for that directory without a persistent lock file. A
private snapshot is used to construct the update and preserve unmanaged bytes;
the updater refuses concurrent edits it detects before publication. It swaps
existing files with the staged update in one atomic operation. For a missing
file, the atomic rename fails if the target has appeared.

This is not a lock on editors or a transaction for the entire installer. An edit
in the final comparison/publication window can be detected **after publication**:
the displaced regular file is retained in a 0600 backup, and the updater returns
nonzero with a recovery warning. It never automatically restores over the target,
which might have been edited again. Inspect the target and backups locally before
retrying or recovering; prior package/linking changes are not rolled back.
SIGKILL or power loss cannot run cleanup: the displaced file remains recoverable,
but may retain its original permissions. Review and tighten recovery-file permissions
locally before retaining it.

Remove the marked block or restore a reviewed backup to undo the Zsh update.
Open a new shell to load changes; no running shell is modified by the updater.

### Shared aliases

The fragment preserves existing aliases **and functions**. Defaults are added
only for missing names: `ls` (`eza -lh --group-directories-first --icons=auto`),
`lt` (`eza --tree --level=2 --long --icons --git`), `cat` (`bat`), `..` (`cd ..`),
`...` (`cd ../..`), and `....` (`cd ../../..`). The `ls`/`lt` defaults require
`eza`; `cat` requires `bat` or `batcat`. When Yazi is installed, the `y` function
passes its arguments to Yazi, changes to Yazi's last directory on quit, and
removes its temporary cwd file. Existing `y` aliases/functions are preserved.
The shared fragment does not initialize Oh My Zsh, `fzf`, or `zoxide`.

## GNOME preferences (separate, opt-in)

`gnome/settings.ini` contains selected appearance, input, window/workspace,
keyboard shortcut, default-terminal, and extension-enable settings. Super+Enter
and GNOME's default-terminal command launch Alacritty. The Alacritty Stow package
also supplies `xdg-terminals.list` and `gnome-xdg-terminals.list`; these preferences
are used by `xdg-terminal-exec` if installed.

**Loading it replaces the custom-shortcut and enabled-extension lists**, including
existing entries on another machine. Review first. It does not install extensions.
Wallpaper, monitors, credentials, and unrelated settings are not modified.

Back up GNOME settings **outside the repository** before loading:

```sh
(umask 077; dconf dump /org/gnome/ > "$HOME/gnome-before-v3.ini")
dconf load / < v3/gnome/settings.ini
```

To restore the previous saved values:

```sh
dconf load /org/gnome/ < "$HOME/gnome-before-v3.ini"
```

For a guided setup backup, use the `~/.dotfiles-gnome-before-v3.*` path printed by
setup instead. This restores keys in the backup but does not remove keys absent
from it. Keep backups private: a dump can contain machine-specific data.

## Checks (no live configuration writes)

```sh
python3 -m unittest discover -s v3/tests -v
for script in v3/*.sh v3/.scripts/*.sh; do bash -n "$script"; done
zsh -n v3/zsh/.config/zsh/v3.zsh
bash -n v3/tmux/.tmux/scripts/rename-window.sh
bash -n v3/tmux/.tmux/scripts/ram_progress.sh
alacritty migrate --dry-run --config-file="$PWD/v3/alacritty/.config/alacritty/alacritty.toml"
git diff --check
```

Tests cover generic/Zsh updater privacy, append/prepend/in-place replacement,
backup placement and permissions, cross-device refusal, idempotency, concurrent
edits and refusal cases; Git rendering with synthetic private identity/overrides;
preview-only setup, bootstrap/config conflict preflights, missing Git-block
command refusal/override/package-stage re-check with a filtered `PATH`,
existing-checkout preservation, mock clone diagnostic privacy, and fresh Zsh
startup with and without optional tools in a temporary home; package linking,
Alacritty TOML validation, and isolated tmux config loading;
Yazi TOML/openers and `y` shell integration; optional Zed linking and unlinking;
Herdr TOML validation and `herdr config check` against a temporary config home
when Herdr is installed; and GNOME schema/value checks
when PyGObject is available. The distro tests exercise both package plans and
mock the package managers. No test installs system packages or clones plugins.
