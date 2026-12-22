"""What the hooks and status line steps share: the Claude Code settings.json."""
import json

from common import IgnoreList, read_json


def load(ctx):
    """Return (path, its content, the list of settings the user chose to skip)."""
    path = ctx.config_dir / "settings.json"
    return path, read_json(path, {}), IgnoreList(ctx.repo / ".install" / "ignore-settings.json")


def is_ours(ctx, entry):
    """An entry is ours when it runs something inside this repo."""
    return str(ctx.repo) in json.dumps(entry)
