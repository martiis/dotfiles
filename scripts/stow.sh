#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
source "$SCRIPT_DIR/scripts/common.sh"
parse_apply "$@"
command -v stow >/dev/null || die 'GNU Stow is required.'
packages=(alacritty zsh tmux herdr-tui yazi)

# Resolve every conflict before linking anything. Never adopt or delete configs.
if ! stow --no-folding -d "$SCRIPT_DIR/stow" -n -t "$HOME" "${packages[@]}" >/dev/null 2>&1; then
  die 'Stow preview failed. Inspect conflicts with the manual preview in docs/setup.md; nothing linked.'
fi
if [[ "$APPLY" == false ]]; then
  info 'Stow preview passed; would link alacritty, zsh, tmux, herdr-tui, and yazi.'
else
  stow --no-folding -d "$SCRIPT_DIR/stow" -t "$HOME" "${packages[@]}"
  info 'Linked alacritty, zsh, tmux, herdr-tui, and yazi.'
fi
