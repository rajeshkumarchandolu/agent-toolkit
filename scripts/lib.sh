# Helpers shared by install.sh and the harness steps (bash 3.2 safe).
# Expects REPO, MODE (install|uninstall|status), DRY_RUN and YES from install.sh.

say() { printf '%s\n' "$*"; }

# Ask a yes/no question. Default is no; --yes answers yes; no terminal answers no.
ask() {
  local reply
  [ "$YES" = 1 ] && return 0
  [ -t 0 ] || return 1
  read -r -p "$1 [y/N] " reply
  case "$reply" in y|Y|yes) return 0 ;; *) return 1 ;; esac
}

# Run a command, unless --dry-run (the caller's message already says what it does).
do_it() { [ "$DRY_RUN" = 1 ] || "$@"; }

# How does $2 (a path in the harness) relate to $1 (an item of this repo)?
#   missing | linked | outdated (ours, points elsewhere in this repo) | foreign (not ours)
link_state() {
  if [ ! -L "$2" ]; then
    [ -e "$2" ] && echo foreign || echo missing
    return
  fi
  case "$(readlink "$2")" in
    "$1")     echo linked ;;
    "$REPO"/*) echo outdated ;;
    *)        echo foreign ;;
  esac
}

# Make every item of repo folder $1 matching glob $3 a symlink inside harness folder $2.
# Only symlinks pointing into this repo are ever changed or removed, so a re-run is safe
# and --uninstall removes exactly what an install created.
sync_links() {
  local src="$1" dest="$2" pattern="$3" item name link target changed=0
  for item in "$src"/$pattern; do
    [ -e "$item" ] || continue
    name="$(basename "$item")"; link="$dest/$name"
    case "$MODE:$(link_state "$item" "$link")" in
      install:missing)
        do_it mkdir -p "$dest"; do_it ln -s "$item" "$link"; say "  linked   $name"; changed=1 ;;
      install:outdated)
        do_it ln -sfn "$item" "$link"; say "  updated  $name"; changed=1 ;;
      install:foreign)
        say "  skipped  $name (already exists and is not from this repo)" ;;
      uninstall:linked|uninstall:outdated)
        do_it rm "$link"; say "  removed  $name"; changed=1 ;;
      status:*)
        say "  $(link_state "$item" "$link")  $name" ;;
    esac
  done
  # Links of ours whose source item no longer exists in the repo.
  for link in "$dest"/*; do
    [ -L "$link" ] || continue
    target="$(readlink "$link")"
    case "$target" in "$src"/*) ;; *) continue ;; esac
    [ -e "$target" ] && continue
    if [ "$MODE" = status ]; then say "  stale    $(basename "$link")"
    else do_it rm "$link"; say "  removed  $(basename "$link") (source is gone)"; changed=1; fi
  done
  [ "$MODE" != status ] && [ "$changed" = 0 ] && say "  nothing to do"
  return 0
}
