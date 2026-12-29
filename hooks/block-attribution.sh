#!/usr/bin/env bash
# Blocks AI attribution in commit messages and PR text: a Co-Authored-By line,
# a "Generated with [...]" footer, or the robot emoji.
# Exit code 2 blocks the tool call and sends the message to Claude.
# shortcut: does not check `git commit -F file`, `gh api` or `--amend --no-edit`.

commit_or_pr='git +[^;&|]*commit|gh +pr'
attribution='co-authored-by|🤖|generated with \['
message="Blocked: remove the Co-Authored-By line, the 'Generated with [...]' footer and the robot emoji from the commit message or PR text, then retry. Write it as the author: a short imperative subject, then a body only if the why is not obvious."

input=$(cat)

# Look only at fields that hold a message, never at file contents.
text=$(printf '%s' "$input" | grep -oE '"(command|message|body|commit_message|commit_title|title)":"([^"\\]|\\.)*"')

# The "if" filter in hooks.json can miss, so skip Bash commands that are not a commit or PR.
if [[ $input == *'"tool_name":"Bash"'* ]]; then
  printf '%s' "$text" | grep -qE "$commit_or_pr" || exit 0
fi

if printf '%s' "$text" | grep -qiE "$attribution"; then
  echo "$message" >&2
  exit 2
fi
