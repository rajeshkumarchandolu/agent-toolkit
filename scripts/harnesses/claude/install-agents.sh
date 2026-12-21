#!/usr/bin/env bash
# Link agents/*.md into the Claude Code agents folder.
set -euo pipefail
. "$REPO/scripts/lib.sh"
sync_links "$REPO/agents" "$CONFIG_DIR/agents" '*.md'
