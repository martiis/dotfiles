#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
source "$SCRIPT_DIR/scripts/common.sh"

APPLY=false
packages=false
for arg in "$@"; do
  case "$arg" in
    --apply) [[ $APPLY == false ]] || die 'Duplicate --apply option.'; APPLY=true ;;
    --packages) [[ $packages == false ]] || die 'Duplicate --packages option.'; packages=true ;;
    *) die 'Expected --apply and/or --packages.' ;;
  esac
done
[[ ${XDG_CONFIG_HOME:-$HOME/.config} == "$HOME/.config" ]] ||
  die 'Hyprland setup requires the default XDG config directory (~/.config).'
command -v stow >/dev/null || die 'Install GNU Stow first, then rerun setup.'
stow --no-folding -d "$SCRIPT_DIR/desktop/hyprland" -t "$HOME" -n -v session ||
  die 'Config conflicts found. Move aside only the files Stow names, then rerun setup.'
if [[ $packages == true ]]; then
  select_package_manager
  [[ $PACKAGE_MANAGER == pacman ]] || die 'Hyprland package installation supports Arch only.'
  source "$SCRIPT_DIR/distro/arch/hyprland.sh"
  install_packages "${HYPRLAND_PACKAGES[@]}"
  if [[ $APPLY == true ]]; then
    pipx install 'terminaltexteffects==0.15.0'
  else
    info 'Would install TerminalTextEffects 0.15.0 with pipx for the screensaver.'
  fi
fi
if [[ $APPLY == true ]]; then
  stow --no-folding -d "$SCRIPT_DIR/desktop/hyprland" -t "$HOME" session
fi
