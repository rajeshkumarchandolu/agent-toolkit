#!/usr/bin/env bash
# atk status line router (script route only; plugins cannot set statusLine).
# settings.json points only here. This file draws nothing itself: it runs each
# segment script with the status JSON on stdin and joins what they print.
# A segment prints nothing to hide itself.
input="$(cat)"
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

# An agent that shows its own state ships a segment next to its file in agents/. One arm per agent.
case "$(printf '%s' "$input" | jq -r '.agent.name // empty' 2>/dev/null)" in
  *ux-designer) agent_segment="$root/agents/ux-designer.statusline.sh" ;;
esac

line=""
for segment in \
  "${agent_segment:-}" \
  "$root/third-party/caveman/src/hooks/caveman-statusline.sh" \
  "$root/third-party/ponytail/hooks/ponytail-statusline.sh"
do
  part="$(printf '%s' "$input" | bash "$segment" 2>/dev/null)"
  [ -n "$part" ] && line="$line${line:+ }$part"
done
echo "$line"
