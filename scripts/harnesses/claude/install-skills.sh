#!/usr/bin/env bash
# Link skills/* into the Claude Code skills folder.
set -euo pipefail
. "$REPO/scripts/lib.sh"
sync_links "$REPO/skills" "$CONFIG_DIR/skills" '*'
