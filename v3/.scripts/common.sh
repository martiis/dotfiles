#!/usr/bin/env bash
# Shared helpers for v3's opt-in setup scripts.
info() { printf '==> %s\n' "$1"; }
warn() { printf 'Warning: %s\n' "$1" >&2; }
die() { warn "$1"; exit 1; }

parse_apply() {
  APPLY=false
  case "${1:-}" in
    "") ;;
    --apply) APPLY=true; shift ;;
    *) die 'Expected --apply or no arguments (preview).' ;;
  esac
  (( $# == 0 )) || die 'Unexpected arguments.'
}

select_package_manager() {
  local key value id='' like=''
  local release=${DOTFILES_OS_RELEASE:-/etc/os-release}
  if [[ -r "$release" ]]; then
    while IFS='=' read -r key value; do
      value=${value//\"/}
      value=${value//\'/}
      case "$key" in
        ID) id=$value ;;
        ID_LIKE) like=$value ;;
      esac
    done < "$release"
  fi
  case " $id $like " in
    *' ubuntu '*) PACKAGE_MANAGER=apt-get; PACKAGE_LABEL=Ubuntu ;;
    *' arch '*) PACKAGE_MANAGER=pacman; PACKAGE_LABEL=Arch ;;
    *) die 'Automatic package installation supports Arch and Ubuntu. Install dependencies yourself and run setup.sh install without --packages.' ;;
  esac
}

require_package_manager() {
  command -v "$PACKAGE_MANAGER" >/dev/null && command -v sudo >/dev/null ||
    die "Installing $PACKAGE_LABEL packages requires $PACKAGE_MANAGER and sudo."
}

install_packages() {
  if [[ "$APPLY" == false ]]; then
    info "Would install $PACKAGE_LABEL packages: $*"
    return
  fi
  require_package_manager
  # Leave confirmation to the package manager.
  case "$PACKAGE_MANAGER" in
    pacman) sudo pacman -S --needed "$@" ;;
    apt-get) sudo apt-get install "$@" ;;
  esac
}

ubuntu_prerequisites_missing() {
  UBUNTU_PREREQUISITES=()
  [[ "$PACKAGE_MANAGER" == apt-get ]] || return 1
  local dependency
  for dependency in stow python3; do
    command -v "$dependency" >/dev/null || UBUNTU_PREREQUISITES+=("$dependency")
  done
  (( ${#UBUNTU_PREREQUISITES[@]} ))
}

ensure_ubuntu_prerequisites() {
  ubuntu_prerequisites_missing || return 0
  if [[ "$APPLY" == false ]]; then
    info "Would refresh APT and install Ubuntu prerequisites: ${UBUNTU_PREREQUISITES[*]}."
    return
  fi
  require_package_manager
  sudo apt-get update
  install_packages "${UBUNTU_PREREQUISITES[@]}"
  if ubuntu_prerequisites_missing; then
    die "Ubuntu prerequisites are still missing on PATH: ${UBUNTU_PREREQUISITES[*]}."
  fi
}

clone_if_missing() {
  local description=$1 url=$2 target=$3 repository resolved
  repository=$(CDPATH= cd -- "$SCRIPT_DIR/.." && pwd -P)
  resolved=$(realpath -m -- "$target")
  case "$resolved" in
    "$repository"|"$repository"/*)
      die 'Refusing to bootstrap plugins inside the dotfiles checkout.' ;;
  esac
  if [[ -d "$target/.git" ]]; then
    info "$description is already installed; leaving it unchanged."
  elif [[ -e "$target" || -L "$target" ]]; then
    die "$description target already exists but is not a Git checkout; leaving it unchanged."
  elif [[ "$APPLY" == false ]]; then
    info "Would clone $description."
  else
    info "Installing $description."
    # Git diagnostics can expose private destination paths, even on success.
    if ! git clone --quiet --depth 1 -- "$url" "$target" >/dev/null 2>&1; then
      die "Could not clone $description; inspect the destination and network locally."
    fi
  fi
}
