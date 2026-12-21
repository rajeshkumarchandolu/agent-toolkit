"""Symlinks from a repo folder into a harness folder.

Only symlinks that point into the repo folder are ever changed or removed, so a re-run is
safe and uninstall removes exactly what an install created.
"""
import os
from pathlib import Path

from common import say


def target(link):
    return Path(os.readlink(link))


def is_ours(link, source):
    return link.is_symlink() and source in target(link).parents


def repo_items(source, pattern):
    """{name: path} of the visible items in the repo folder that should be linked."""
    return {i.name: i for i in sorted(source.glob(pattern)) if not i.name.startswith(".") and i.exists()}


def our_links(source, dest):
    return [link for link in sorted(dest.iterdir()) if is_ours(link, source)] if dest.is_dir() else []


def state(item, link, source):
    """missing | linked | outdated (ours, points elsewhere in the repo) | foreign (not ours)."""
    if is_ours(link, source):
        return "linked" if target(link) == item else "outdated"
    return "foreign" if link.is_symlink() or link.exists() else "missing"


def link_items(source, dest, pattern="*"):
    items = repo_items(source, pattern)
    changed = False
    for name, item in items.items():
        link = dest / name
        current = state(item, link, source)
        if current == "foreign":
            say(f"  skipped  {source.name}/{name} (already exists and is not from this repo)")
        elif current != "linked":
            say(f"  {'linked' if current == 'missing' else 'updated':8} {source.name}/{name}")
            dest.mkdir(parents=True, exist_ok=True)
            if current == "outdated":
                link.unlink()
            link.symlink_to(item)
            changed = True
    for link in our_links(source, dest):
        if link.name not in items:
            say(f"  removed  {source.name}/{link.name} (no longer in the repo)")
            link.unlink()
            changed = True
    if not changed:
        say(f"  {source.name}: nothing to do")


def unlink_items(source, dest):
    links = our_links(source, dest)
    for link in links:
        say(f"  removed  {source.name}/{link.name}")
        link.unlink()
    if not links:
        say(f"  {source.name}: nothing to do")


def show_items(source, dest, pattern="*"):
    items = repo_items(source, pattern)
    for name, item in items.items():
        say(f"  {state(item, dest / name, source):9} {source.name}/{name}")
    for link in our_links(source, dest):
        if link.name not in items:
            say(f"  stale     {source.name}/{link.name}")
