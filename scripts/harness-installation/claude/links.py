"""Link skills/ and agents/ into the Claude Code config folder."""
from symlinks import link_items, show_items, unlink_items

FOLDERS = {"skills": "*", "agents": "*.md"}  # repo folder: which items to link


def install(ctx):
    for folder, pattern in FOLDERS.items():
        link_items(ctx.repo / folder, ctx.config_dir / folder, pattern)


def uninstall(ctx):
    for folder in FOLDERS:
        unlink_items(ctx.repo / folder, ctx.config_dir / folder)


def status(ctx):
    for folder, pattern in FOLDERS.items():
        show_items(ctx.repo / folder, ctx.config_dir / folder, pattern)
