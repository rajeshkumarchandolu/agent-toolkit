#!/usr/bin/env bash
# Manual installer: links this repo's skills and agents into a harness config folder.
# Use it OR the plugin, never both. Safe to re-run (for example after git pull).
# Usage: ./install.sh [--harness NAME] [--dry-run] [--status] [--uninstall] [--yes]
set -euo pipefail

REPO="$(cd "$(dirname "$0")" && pwd)"
MODE=install DRY_RUN=0 YES=0 HARNESS=""
while [ $# -gt 0 ]; do
  case "$1" in
    --harness)   HARNESS="${2:?--harness needs a name}"; shift ;;
    --dry-run)   DRY_RUN=1 ;;
    --status)    MODE=status ;;
    --uninstall) MODE=uninstall ;;
    --yes)       YES=1 ;;
    -h|--help)   sed -n '2,4p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *)           echo "unknown option: $1 (try --help)" >&2; exit 2 ;;
  esac
  shift
done
export REPO MODE DRY_RUN YES
. "$REPO/scripts/lib.sh"

# Pick the harness: the only one, the one asked for, or ask.
available="$(ls "$REPO/scripts/harnesses")"
if [ -z "$HARNESS" ]; then
  if [ "$(echo "$available" | wc -l)" -eq 1 ]; then HARNESS="$available"
  else say "Harnesses: $(echo $available)"; read -r -p "Which one? " HARNESS; fi
fi
[ -d "$REPO/scripts/harnesses/$HARNESS" ] || { say "No harness '$HARNESS'. Available: $(echo $available)"; exit 2; }
. "$REPO/scripts/harnesses/$HARNESS/harness.sh"
export CONFIG_DIR

# The links point into third-party/, so the submodules must be downloaded first.
if [ "$MODE" = install ]; then
  missing="$(git -C "$REPO" submodule status 2>/dev/null | grep -c '^-' || true)"
  if [ "$missing" -gt 0 ]; then
    say "This project uses submodules and $missing are not downloaded."
    cmd="git -C $REPO submodule update --init --recursive"
    if [ "$DRY_RUN" = 1 ]; then say "(dry-run) would run: $cmd"
    elif ask "I will run '$cmd'. OK?"; then $cmd
    else say "Cannot continue without the submodules."; exit 1; fi
  fi
  harness_guard
fi

note=""; [ "$DRY_RUN" = 1 ] && note=" (dry-run)"
say "$LABEL ($CONFIG_DIR): $MODE$note"
for step in "$REPO/scripts/harnesses/$HARNESS"/install-*.sh; do
  name="$(basename "$step" .sh)"
  say "- ${name#install-}"
  bash "$step"
done
