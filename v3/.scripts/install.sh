#!/usr/bin/env bash
set -euo pipefail
SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
source "$SCRIPT_DIR/.scripts/common.sh"
source "$SCRIPT_DIR/.scripts/zsh.sh"
source "$SCRIPT_DIR/.scripts/git.sh"

APPLY=false
PACKAGES=false
BACKUP_DIR=''
ALLOW_MISSING_DEPS=false
while (( $# )); do
  case "$1" in
    --apply) APPLY=true ;;
    --packages) PACKAGES=true ;;
    --allow-missing-deps) ALLOW_MISSING_DEPS=true ;;
    --backup-dir)
      (( $# >= 2 )) && [[ -n "$2" ]] || die 'Expected a directory after --backup-dir.'
      BACKUP_DIR=$2; shift ;;
    --help|-h)
      printf '%s\n' 'Usage: bash v3/setup.sh install [--apply] [--packages] [--allow-missing-deps] [--backup-dir DIR]' \
        'Default: preview linking and the Zsh/Git managed blocks.' \
        '--apply writes changes; --packages also enables package/bootstrap steps.' \
        '--allow-missing-deps writes the Git block even if delta/nano are missing.'
      exit 0 ;;
    *) die 'Unknown argument. Use --help.' ;;
  esac
  shift
done

if [[ "$PACKAGES" == true ]]; then
  select_package_manager
  if [[ "$APPLY" == true ]]; then
    ensure_ubuntu_prerequisites
  elif ubuntu_prerequisites_missing && ! command -v stow >/dev/null; then
    info 'The config preview needs Stow. Showing the package plan only; use install --apply --packages to install prerequisites and check configs.'
    exec bash "$SCRIPT_DIR/.scripts/packages.sh"
  fi
fi

# Check configs before installing the remaining packages or writing configs.
bash "$SCRIPT_DIR/.scripts/stow.sh"
requested_apply=$APPLY
APPLY=false
configure_zshrc
configure_git
check_git_dependencies
APPLY=$requested_apply
if [[ "$APPLY" == true ]]; then
  ATOMIC_MOVE_DIR="$SCRIPT_DIR/.scripts"
  source "$ATOMIC_MOVE_DIR/atomic-move.sh"
  select_atomic_move || die "$ATOMIC_MOVE_REQUIREMENTS"
fi
if [[ "$PACKAGES" == true ]]; then
  bash "$SCRIPT_DIR/.scripts/packages.sh"
fi
if [[ "$APPLY" == true ]]; then
  if [[ "$PACKAGES" == true ]]; then
    bash "$SCRIPT_DIR/.scripts/packages.sh" --apply
    check_git_dependencies installed
  fi
  bash "$SCRIPT_DIR/.scripts/stow.sh" --apply
  configure_zshrc
  configure_git
fi
info 'GNOME settings are separate and were not applied.'
