#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
source "$SCRIPT_DIR/scripts/common.sh"

install_flea() (
  local version=0.5.2 installer
  local desktop_entry="${XDG_DATA_HOME:-$HOME/.local/share}/applications/com.thisisgm.flea.desktop"
  if [[ ! -x $HOME/.local/bin/flea || ! -f $desktop_entry ]]; then
    installer=$(mktemp)
    trap 'rm -f -- "$installer"' EXIT
    curl --disable -fsSL --proto '=https' --proto-redir '=https' --max-time 30 \
      "https://raw.githubusercontent.com/thisisgm/flea/v$version/packaging/install.sh" -o "$installer"
    printf '%s  %s\n' d70ae1c8acd992e64af23ecfea81acbc8f7ab360db91ef244d15a8ff7afe9de2 "$installer" |
      sha256sum --check --strict --status || die 'Flea installer checksum does not match.'
    unset FLEA_BIN_DIR FLEA_INSTALL_BASE_URL FLEA_INSTALL_FEED_URL
    bash "$installer" --version "$version"
  fi
  mkdir -p -- "$HOME/.config"
  xdg-mime default com.thisisgm.flea.desktop inode/directory
)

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
    install_flea
  else
    info 'Would install TerminalTextEffects 0.15.0 with pipx for the screensaver.'
    info 'Would install Flea if needed and make it the default for opening folders.'
  fi
fi
if [[ $APPLY == true ]]; then
  stow --no-folding -d "$SCRIPT_DIR/desktop/hyprland" -t "$HOME" session
fi
