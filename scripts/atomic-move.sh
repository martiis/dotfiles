# Select atomic rename operations without falling back to copy or overwrite.
ATOMIC_MOVE_REQUIREMENTS='Atomic config updates require flock and GNU mv with atomic publication or Python 3 with Linux renameat2.'
select_atomic_move() {
  local version help
  command -v flock >/dev/null || return 1
  version=$(LC_ALL=C mv --version 2>/dev/null) || return 1
  [[ "$version" == *'GNU coreutils'* ]] || return 1
  help=$(LC_ALL=C mv --help 2>/dev/null) || return 1
  if [[ "$help" == *'--exchange'* && "$help" == *'--no-copy'* && "$help" == *'none-fail'* ]]; then
    ATOMIC_MOVE_BACKEND=mv
  elif python3 -I "$ATOMIC_MOVE_DIR/atomic-move.py" check >/dev/null 2>&1; then
    ATOMIC_MOVE_BACKEND=python
  else
    return 1
  fi
}

atomic_move() {
  local operation=$1
  shift
  if [[ "$ATOMIC_MOVE_BACKEND" == python ]]; then
    python3 -I "$ATOMIC_MOVE_DIR/atomic-move.py" "$operation" "$@"
  else
    case "$operation" in
      stage) mv --no-copy -T -- "$@" ;;
      exchange) mv --exchange --no-copy -T -- "$@" ;;
      create) mv --update=none-fail --no-copy -T -- "$@" ;;
    esac
  fi
}
