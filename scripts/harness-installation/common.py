"""Helpers shared by the harness installers."""
import difflib
import json
import os
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path


@dataclass
class Ctx:
    repo: Path
    yes: bool
    config_dir: Path  # the harness config folder, for example ~/.claude


def say(text):
    print(text)


def ask(ctx, question, risky=False):
    """Yes/no question. The default is no. --yes answers yes, except to `risky` questions
    (the ones that would overwrite something of the user's)."""
    if ctx.yes and not risky:
        return True
    if not sys.stdin.isatty():
        return False
    return input(f"{question} [y/N] ").strip().lower() in ("y", "yes")


def decide(ctx, question, ignored, key, risky=False):
    """Ask. A 'no' is remembered in `ignored`, so the next run does not ask again.
    Without a terminal nothing can be asked, so skip without remembering."""
    if not sys.stdin.isatty() and not (ctx.yes and not risky):
        say(f"  skipped  {key} (needs a terminal to ask)")
        return False
    if ask(ctx, question, risky):
        return True
    ignored.add(key)
    say(f"  skipped  {key} (remembered in {ignored.path.name}; remove it there to be asked again)")
    return False


def show_diff(old, new):
    """Print a unified diff of two JSON values."""
    lines = difflib.unified_diff(json.dumps(old, indent=2).splitlines(),
                                 json.dumps(new, indent=2).splitlines(),
                                 "yours", "this repo", lineterm="")
    say("\n".join(lines))


def read_json(path, default):
    return json.loads(path.read_text()) if path.exists() else default


def write_json(path, data, backup=True):
    """Write JSON through symlinks, atomically, keeping a timestamped copy of the old file."""
    real = path.resolve()
    real.parent.mkdir(parents=True, exist_ok=True)
    if backup and real.exists():
        shutil.copy2(real, real.with_name(f"{real.name}.atk-backup-{time.strftime('%Y%m%d-%H%M%S')}"))
    temp = real.with_name(real.name + ".atk-temp")
    temp.write_text(json.dumps(data, indent=2) + "\n")
    if real.exists():
        shutil.copymode(real, temp)
    os.replace(temp, real)


class IgnoreList:
    """Names the user chose to skip, in a per-machine file (.install/ is gitignored)."""

    def __init__(self, path):
        self.path = path
        self.names = read_json(path, [])

    def __contains__(self, name):
        return name in self.names

    def add(self, name):
        self.names.append(name)
        write_json(self.path, self.names, backup=False)


def remind_ignored(ignored):
    if ignored.names:
        say(f"  Skipped items are listed in {ignored.path}. To install one, remove it there and re-run.")


def map_strings(value, change):
    """Apply `change` to every string inside a JSON value."""
    if isinstance(value, str):
        return change(value)
    if isinstance(value, dict):
        return {key: map_strings(item, change) for key, item in value.items()}
    if isinstance(value, list):
        return [map_strings(item, change) for item in value]
    return value


def ensure_submodules(ctx):
    """The links point into third-party/, so the submodules must be downloaded first."""
    status = subprocess.run(["git", "-C", str(ctx.repo), "submodule", "status"],
                            capture_output=True, text=True).stdout
    missing = [line for line in status.splitlines() if line.startswith("-")]
    if not missing:
        return
    command = ["git", "-C", str(ctx.repo), "submodule", "update", "--init", "--recursive"]
    say(f"This project uses submodules and {len(missing)} are not downloaded.")
    if ask(ctx, f"I will run '{' '.join(command)}'. OK?"):
        subprocess.run(command, check=True)
    else:
        sys.exit("Cannot continue without the submodules.")
