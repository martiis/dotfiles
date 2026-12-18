#!/usr/bin/env bash
install_core_tools() {
  case "$PACKAGE_MANAGER" in
    pacman) source "$SCRIPT_DIR/distro/arch/core.sh" ;;
    apt-get)
      source "$SCRIPT_DIR/distro/ubuntu/core.sh"
      info 'The Ubuntu package stage does not install Yazi, lazygit, or MesloLGS Nerd Font Mono. Install them separately if needed.' ;;
  esac
  install_packages "${CORE_PACKAGES[@]}"
}
