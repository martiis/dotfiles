#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
source "$SCRIPT_DIR/.scripts/common.sh"
source "$SCRIPT_DIR/.scripts/core.sh"
source "$SCRIPT_DIR/.scripts/tmux.sh"
source "$SCRIPT_DIR/.scripts/zsh.sh"
parse_apply "$@"
select_package_manager

# Package/bootstrap stage only: no linking or modification of .zshrc.
ensure_ubuntu_prerequisites
install_core_tools
install_tmux
install_zsh
install_zsh_plugins
info 'The package stage does not change Zsh startup or the default login shell.'
