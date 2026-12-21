# Claude Code harness. Sourced by install.sh.
LABEL="Claude Code"
CONFIG_DIR="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"

# Refuse to install while the plugin is installed: everything would load twice.
harness_guard() {
  if ! command -v claude >/dev/null; then
    say "note: claude CLI not found, so the plugin conflict check is skipped"
  elif claude plugin list 2>/dev/null | grep -q 'atk@'; then
    say "The atk plugin is installed. Use the plugin or this script, not both."
    say "Remove the plugin first: claude plugin uninstall atk@rchandol"
    return 1
  fi
}
