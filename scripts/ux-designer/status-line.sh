#!/usr/bin/env bash
# Status line segment for the ux-designer agent. scripts/statusline.sh runs it with the Claude status
# JSON on stdin, so it must never fail: on any problem it prints nothing and exits 0, which hides it.
#
#   [ux-designer: stage 6/8 screens | working on: Product detail | screens done 2/6]
#
# Reads <project>/.ux-designer/status.json, which the agent keeps up to date:
#   {"phase": "screens", "current": "Product detail", "done": 2, "total": 6}
# "current" is optional. Screens are shown once "total" is above 0.

command -v jq >/dev/null 2>&1 || exit 0

project_dir="$(jq -r '.workspace.project_dir // empty' 2>/dev/null)"
[ -n "$project_dir" ] || exit 0

status_file="$project_dir/.ux-designer/status.json"
[ -r "$status_file" ] || exit 0

# The file is written by a model, so cut long text and strip control characters (a stray escape
# sequence would otherwise reach the terminal).
jq -r '
  def clip(n): if length > n then .[0:n - 1] + "…" else . end;

  ["discovery", "story", "style", "assets", "components", "screens", "verify", "done"] as $stages
  | (.phase | tostring) as $phase
  | ($stages | index($phase)) as $i
  | "[ux-designer: stage \(if $i then $i + 1 else "?" end)/\($stages | length) \($phase)"
    + (if .current then " | working on: \(.current | tostring | clip(40))" else "" end)
    + (if (.total // 0) > 0 then " | screens done \(.done // 0)/\(.total)" else "" end)
    + "]"
' "$status_file" 2>/dev/null | tr -d '\000-\037'

exit 0
