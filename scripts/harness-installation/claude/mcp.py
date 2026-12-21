"""Add this repo's MCP servers (.mcp.json) to Claude Code, one server at a time."""
import getpass
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from common import IgnoreList, decide, map_strings, read_json, remind_ignored, say, show_diff

PLACEHOLDER = re.compile(r"\$\{user_config\.(\w+)\}")  # a value the user is asked for; group 1 is its key


def wanted(ctx):
    return read_json(ctx.repo / ".mcp.json", {})["mcpServers"]


def installed():
    """The user-scope servers Claude Code already has."""
    folder = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home())
    return read_json(folder / ".claude.json", {}).get("mcpServers", {})


def mask(server, have):
    """`have`, with every value that fills a ${user_config.X} of `server` shown as that
    placeholder. A real token then never gets printed, and an unchanged server compares equal."""
    if isinstance(server, str) and PLACEHOLDER.search(server):
        pattern = ".+".join(re.escape(part) for part in PLACEHOLDER.sub("\0", server).split("\0"))
        return server if isinstance(have, str) and re.fullmatch(pattern, have) else have
    if isinstance(server, dict) and isinstance(have, dict):
        return {key: mask(server.get(key), value) for key, value in have.items()}
    return have


def claude_mcp(*args):
    result = subprocess.run(["claude", "mcp", *args], capture_output=True, text=True)
    if result.returncode:
        say(f"  failed   claude mcp {args[0]} {args[1]}: {result.stderr.strip()}")
    return result.returncode == 0


def ask_values(ctx, server):
    """Ask for each ${user_config.KEY} the server uses (hidden when sensitive). None = skipped."""
    declared = read_json(ctx.repo / ".claude-plugin" / "plugin.json", {}).get("userConfig", {})
    answers = {}
    for key in sorted(set(PLACEHOLDER.findall(json.dumps(server)))):
        field = declared.get(key, {})
        prompt = f"  {field.get('title', key)} ({field.get('description', '')}); empty to skip: "
        answers[key] = (getpass.getpass if field.get("sensitive") else input)(prompt).strip()
        if not answers[key]:
            return None
    return answers


def save(ctx, name, server, ignored):
    """Register the server with the user's own values filled in."""
    answers = {}
    if PLACEHOLDER.search(json.dumps(server)):
        if not sys.stdin.isatty():
            say(f"  skipped  {name} (needs a terminal to ask for its values)")
            return
        answers = ask_values(ctx, server)
        if answers is None:
            ignored.add(name)
            say(f"  skipped  {name} (remembered in {ignored.path.name})")
            return
    filled = map_strings(server, lambda text: PLACEHOLDER.sub(lambda m: answers[m.group(1)], text))
    if name in installed():
        claude_mcp("remove", name, "--scope", "user")
    if claude_mcp("add-json", name, json.dumps(filled), "--scope", "user"):
        say(f"  saved    {name}")


def install(ctx):
    if not shutil.which("claude"):
        say("  skipped  claude CLI not found")
        return
    ignored = IgnoreList(ctx.repo / ".install" / "ignore-mcp.json")
    have = installed()
    for name, server in wanted(ctx).items():
        if name in ignored:
            say(f"  ignored  {name}")
        elif name not in have:
            if decide(ctx, f"  Add MCP server '{name}'?", ignored, name):
                save(ctx, name, server, ignored)
        elif mask(server, have[name]) == server:
            say(f"  present  {name}")
        else:
            show_diff(mask(server, have[name]), server)
            if decide(ctx, f"  Replace your '{name}' with this repo's version?", ignored, name, risky=True):
                save(ctx, name, server, ignored)
    remind_ignored(ignored)


def uninstall(ctx):
    have = installed()
    removed = False
    for name, server in wanted(ctx).items():
        if name not in have:
            continue
        if mask(server, have[name]) != server:
            say(f"  kept     {name} (differs from this repo's version)")
        elif shutil.which("claude") and claude_mcp("remove", name, "--scope", "user"):
            say(f"  removed  {name}")
            removed = True
    if not removed:
        say("  nothing to do")


def status(ctx):
    ignored = IgnoreList(ctx.repo / ".install" / "ignore-mcp.json")
    have = installed()
    for name, server in wanted(ctx).items():
        if name in ignored:
            state = "ignored"
        elif name not in have:
            state = "missing"
        else:
            state = "present" if mask(server, have[name]) == server else "differs"
        say(f"  {state:9} {name}")
