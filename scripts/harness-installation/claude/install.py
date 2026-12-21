#!/usr/bin/env python3
"""Install this repo into Claude Code. A new harness is a folder like this one."""
import os
import shutil
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # runner.py, common.py
from common import say  # noqa: E402
from runner import run  # noqa: E402
import hooks, links, mcp, memory, status_line  # noqa: E402,E401


def config_dir():
    return Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")


def plugin_installed():
    if not shutil.which("claude"):
        say("note: claude CLI not found, so the plugin check is skipped")
        return False
    plugins = subprocess.run(["claude", "plugin", "list"], capture_output=True, text=True).stdout
    return "atk@" in plugins


if __name__ == "__main__":
    run(
        label="Claude Code",
        repo=Path(__file__).resolve().parents[3],
        config_dir=config_dir(),
        steps=[links, memory, mcp, hooks, status_line],
        plugin_steps=[memory, status_line],  # the plugin provides skills, agents, hooks and MCP
        plugin_installed=plugin_installed,
    )
