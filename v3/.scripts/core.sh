#!/usr/bin/env bash
install_core_tools() {
  case "$PACKAGE_MANAGER" in
    pacman)
      install_packages stow git alacritty libpulse eza bat fzf zoxide git-delta nano gnupg \
        wl-clipboard lazygit fd ripgrep yazi ttf-meslo-nerd sound-theme-freedesktop ;;
    apt-get)
      info 'The Ubuntu package stage does not install Yazi, lazygit, or MesloLGS Nerd Font Mono. Install them separately if needed.'
      install_packages git alacritty pulseaudio-utils eza bat fzf zoxide git-delta nano gnupg \
        wl-clipboard fd-find ripgrep sound-theme-freedesktop ;;
  esac
}
