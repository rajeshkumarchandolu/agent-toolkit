"""The flow every harness installer shares: read the flags, pick the mode, run the steps."""
import argparse
import sys

from common import Ctx, ensure_submodules, say


def parse_args(label):
    parser = argparse.ArgumentParser(description=f"Install this repo into {label}. Safe to re-run.")
    parser.add_argument("--yes", action="store_true", help="answer yes to every safe question")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--status", action="store_true", help="show what is installed")
    mode.add_argument("--uninstall", action="store_true", help="remove what this script installed")
    return parser.parse_args()


def run(label, repo, config_dir, steps, plugin_steps=(), plugin_installed=lambda: False):
    """`steps` is everything to install; `plugin_steps` is what is left to do when the atk plugin
    is installed in the harness and already provides the rest."""
    args = parse_args(label)
    ctx = Ctx(repo, args.yes, config_dir)

    if args.uninstall:
        mode = "uninstall"
    elif args.status:
        mode = "status"
    elif plugin_installed():
        mode = "plugin"
    else:
        mode = "install"
    say(f"{label} ({config_dir}): {mode}")

    if mode == "install":
        ensure_submodules(ctx)  # the links and the status line point into third-party/
        for step in steps:
            say(f"- {step.__name__}")
            step.install(ctx)
    elif mode == "plugin":
        say(f"The atk plugin is installed and provides the rest. Installing only: "
            f"{', '.join(step.__name__ for step in plugin_steps)}")
        ensure_submodules(ctx)
        for step in plugin_steps:
            say(f"- {step.__name__}")
            step.install(ctx)
    elif mode == "uninstall":
        for step in steps:
            say(f"- {step.__name__}")
            step.uninstall(ctx)
    elif mode == "status":
        for step in steps:
            say(f"- {step.__name__}")
            step.status(ctx)
    else:
        sys.exit(f"unknown mode: {mode}")
