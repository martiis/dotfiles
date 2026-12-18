#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
source "$SCRIPT_DIR/scripts/common.sh"

stow_gnome_terminal() {
  [[ ${XDG_CONFIG_HOME:-$HOME/.config} == "$HOME/.config" ]] ||
    die 'GNOME terminal setup requires the default XDG config directory (~/.config).'
  command -v stow >/dev/null || die 'Install GNU Stow first, then rerun setup.'
  stow --no-folding -d "$SCRIPT_DIR/desktop/gnome" -t "$HOME" "$@" terminal
}

case "${1:-}" in
  --help|-h)
    printf '%s\n' 'Usage: bash setup.sh [command] [options]' \
      'No command: choose what to install and confirm before anything changes.' \
      '  install         Preview or apply the base setup. See install --help.' \
      '  packages        Preview or install base packages and plugins.' \
      '  stow            Preview or link the base configs.' \
      '  hyprland        Preview or link the Hyprland session. Add --packages for Arch packages.' \
      '  gnome-terminal  Preview or link the GNOME terminal list without importing preferences.' \
      '  migrate-links   Preview or relink existing v3 file symlinks to the new layout.' \
      '  update-zshrc    Preview or update the managed Zsh block.' \
      '  update-block    Preview or update a managed block in a file.' \
      'Use --apply after the command to make changes.'
    exit 0 ;;
  install|packages|stow|update-zshrc|update-block)
    command=$1
    shift
    exec bash "$SCRIPT_DIR/scripts/$command.sh" "$@" ;;
  hyprland)
    shift
    exec bash "$SCRIPT_DIR/scripts/hyprland.sh" "$@" ;;
  gnome-terminal)
    shift
    parse_apply "$@"
    stow_gnome_terminal -n -v || die 'Could not preview linking the GNOME terminal list.'
    if [[ $APPLY == true ]]; then stow_gnome_terminal; fi
    exit 0 ;;
  migrate-links)
    shift
    command -v python3 >/dev/null || die 'Install Python 3 to migrate existing links.'
    exec python3 "$SCRIPT_DIR/scripts/migrate-links.py" "$@" ;;
  '')
    (( $# == 0 )) || die 'Unknown command. Use setup.sh --help.' ;;
  *) die 'Unknown command. Use setup.sh --help.' ;;
esac
[[ -t 0 ]] || die 'Guided setup needs a terminal. Use setup.sh install for non-interactive setup.'

ask() {
  local answer
  while true; do
    printf '%s [y/N] ' "$1"
    IFS= read -r answer || die 'Input closed. Setup cancelled.'
    case "$answer" in
      [yY]|[yY][eE][sS]) return 0 ;;
      ''|[nN]|[nN][oO]) return 1 ;;
      *) info 'Enter y or n.' ;;
    esac
  done
}

base=false
herdr_app=false
zed=false
gnome=false
gnome_terminal=false
ask 'Install the standard dotfiles, base packages, and plugins (includes the Herdr TUI config)?' && base=true
ask 'Set up Herdr App and Herdr Core with the desktop config and Pi sidebar?' && herdr_app=true
ask 'Set up Zed with the dotfiles settings and keymap?' && zed=true
ask 'Import GNOME preferences? This replaces your custom shortcut and enabled extension lists after a backup.' && gnome=true
ask 'Link the GNOME terminal list for Alacritty?' && gnome_terminal=true

if [[ $base == false && $herdr_app == false && $zed == false && $gnome == false && $gnome_terminal == false ]]; then
  info 'Nothing selected. No changes made.'
  exit 0
fi

if [[ $base == true || $herdr_app == true || $zed == true ]]; then
  select_package_manager
fi

stow_packages=()
arch_packages=()
aur_packages=()
aur_helper=''
if [[ $herdr_app == true ]]; then
  [[ ${HERDR_APP_HOME:-$HOME/.config/herdr-app} == "$HOME/.config/herdr-app" ]] ||
    die 'Unset HERDR_APP_HOME or set it to the default before linking Herdr App settings.'
  stow_packages+=(herdr-app)
  if [[ $PACKAGE_MANAGER == pacman ]]; then
    if [[ $base == false ]]; then arch_packages+=(lazygit ttf-meslo-nerd); fi
    if ! command -v herdr-app >/dev/null; then aur_packages+=(herdr-app-bin); fi
    if ! command -v herdr-core >/dev/null; then aur_packages+=(herdr-core-bin); fi
  else
    command -v herdr-app >/dev/null && command -v herdr-core >/dev/null ||
      die 'Install Herdr App and Herdr Core and put herdr-app and herdr-core on PATH before selecting their configs on Ubuntu.'
  fi
fi
if [[ $zed == true ]]; then
  stow_packages+=(zed)
  if [[ $PACKAGE_MANAGER == pacman ]]; then
    arch_packages+=(zed adwaita-fonts)
  else
    command -v zed >/dev/null ||
      die 'Install Zed and put zed on PATH before selecting its configs on Ubuntu.'
  fi
fi

if [[ $base == true || ${#arch_packages[@]} -gt 0 ]]; then
  require_package_manager
fi
if (( ${#aur_packages[@]} )); then
  (( EUID != 0 )) || die 'Run setup as your regular user to install AUR packages.'
  for helper in yay paru; do
    if command -v "$helper" >/dev/null; then
      aur_helper=$helper
      break
    fi
  done
  [[ -n $aur_helper ]] || die 'Install yay or paru first, or install Herdr App and Herdr Core yourself and rerun setup.'
fi
if [[ $gnome == true ]]; then
  command -v dconf >/dev/null && [[ -n ${DBUS_SESSION_BUS_ADDRESS:-} ]] ||
    die 'Run GNOME setup from a GNOME desktop terminal with dconf installed.'
fi

if [[ $base == true || ${#stow_packages[@]} -gt 0 ]] && ubuntu_prerequisites_missing; then
  info "Setup needs these Ubuntu prerequisites before it can preview the config links: ${UBUNTU_PREREQUISITES[*]}."
  if ! ask 'Refresh APT and install the missing prerequisites now?'; then
    info 'Setup cancelled. No changes made.'
    exit 0
  fi
  APPLY=true
  ensure_ubuntu_prerequisites
fi

APPLY=false
printf '\n%s\n' 'Setup preview'
if [[ $base == true ]]; then bash "$SCRIPT_DIR/scripts/install.sh" --packages; fi
if [[ $gnome_terminal == true ]]; then
  stow_gnome_terminal -n -v || die 'Could not preview linking the GNOME terminal list.'
  info 'Would link the GNOME terminal list.'
fi
if (( ${#stow_packages[@]} )); then
  [[ ${XDG_CONFIG_HOME:-$HOME/.config} == "$HOME/.config" ]] ||
    die 'Optional app configs require the default XDG config directory (~/.config).'
  command -v stow >/dev/null || die 'Install GNU Stow first, then rerun setup.'
  stow --no-folding -d "$SCRIPT_DIR/stow" -t "$HOME" -n -v "${stow_packages[@]}" ||
    die 'Config conflicts found. Back up and move aside only the files Stow names, then rerun setup.'
  info "Would link these configs: ${stow_packages[*]}."
fi
if (( ${#arch_packages[@]} )); then install_packages "${arch_packages[@]}"; fi
if (( ${#aur_packages[@]} )); then info "Would install AUR packages with $aur_helper: ${aur_packages[*]}."; fi
if [[ $gnome == true ]]; then info 'Would back up GNOME preferences to your home directory and import the dotfiles preferences.'; fi

if ! ask 'Apply this plan?'; then
  info 'Setup cancelled. No configs changed.'
  exit 0
fi

APPLY=true
if [[ $base == true ]]; then bash "$SCRIPT_DIR/scripts/install.sh" --apply --packages; fi
if (( ${#arch_packages[@]} )); then install_packages "${arch_packages[@]}"; fi
if (( ${#aur_packages[@]} )); then "$aur_helper" -S --needed "${aur_packages[@]}"; fi
if (( ${#stow_packages[@]} )); then stow --no-folding -d "$SCRIPT_DIR/stow" -t "$HOME" "${stow_packages[@]}"; fi
if [[ $gnome_terminal == true ]]; then stow_gnome_terminal; fi
if [[ $gnome == true ]]; then
  backup=$(mktemp "$HOME/.dotfiles-gnome-before-v3.XXXXXXXX")
  if ! dconf dump /org/gnome/ > "$backup"; then
    rm -f -- "$backup"
    die 'Could not back up GNOME preferences. No preferences imported.'
  fi
  info "Saved GNOME preferences to ~/${backup##*/}."
  dconf load / < "$SCRIPT_DIR/desktop/gnome/settings.ini" ||
    die 'GNOME import failed. See docs/setup.md for how to load the saved preferences.'
fi
info 'Setup complete.'
