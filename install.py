#!/usr/bin/env python3
"""Manual installer. Pick the tool to install into; that tool's own installer does the work.

Usage: ./install.py [HARNESS] [options]    (try ./install.py claude --help)
"""
import subprocess
import sys
from pathlib import Path

HARNESSES = Path(__file__).resolve().parent / "scripts" / "harness-installation"


def choose(available):
    """Ask which harness to install into (a single one needs no question)."""
    if len(available) == 1:
        return available[0]
    for number, name in enumerate(available, 1):
        print(f"  {number}. {name}")
    answer = input("Install into which one (number or name)? ").strip()
    if answer.isdigit() and 0 < int(answer) <= len(available):
        return available[int(answer) - 1]
    return answer


def main():
    args = sys.argv[1:]
    available = sorted(d.name for d in HARNESSES.iterdir() if (d / "install.py").exists())
    name = args.pop(0) if args and not args[0].startswith("-") else choose(available)
    if name not in available:
        sys.exit(f"No harness '{name}'. Available: {', '.join(available)}")
    installer = HARNESSES / name / "install.py"
    sys.exit(subprocess.run([sys.executable, str(installer), *args]).returncode)


main()
