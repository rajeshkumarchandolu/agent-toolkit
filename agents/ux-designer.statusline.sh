#!/usr/bin/env bash
# Status line segment for the ux-designer agent, for example: [ux: hero | screens 1/4]
# Reads <project>/.ux-designer/status.json, which the agent keeps up to date. Prints nothing without it.
file="$(jq -r '.workspace.project_dir')/.ux-designer/status.json"
[ -f "$file" ] || exit 0

jq -r '"[ux: \(.phase) | screens \(.done)/\(.total)]"' "$file" | tr -d '\000-\037'
