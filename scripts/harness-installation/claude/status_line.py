"""Set the Claude Code status line to this repo's scripts/statusline.sh."""
from common import decide, remind_ignored, say, show_diff, write_json
from settings_json import is_ours, load


def wanted(ctx):
    return {"type": "command", "command": str(ctx.repo / "scripts" / "statusline.sh")}


def install(ctx):
    path, settings, ignored = load(ctx)
    line, have = wanted(ctx), settings.get("statusLine")
    if "statusLine" in ignored:
        say("  ignored  statusLine")
    elif have == line:
        say("  present  statusLine")
    else:
        if have:
            show_diff(have, line)
        if not have or decide(ctx, "  Replace your statusLine with this repo's?", ignored, "statusLine", risky=True):
            settings["statusLine"] = line
            write_json(path, settings)
            say(f"  {'updated' if have else 'added':8} statusLine")
    remind_ignored(ignored)


def uninstall(ctx):
    path, settings, _ = load(ctx)
    if is_ours(ctx, settings.get("statusLine")):
        del settings["statusLine"]
        write_json(path, settings)
        say("  removed  statusLine")
    else:
        say("  nothing to do")


def status(ctx):
    _, settings, ignored = load(ctx)
    have = settings.get("statusLine")
    state = ("ignored" if "statusLine" in ignored else "present" if have == wanted(ctx)
             else "differs" if have else "missing")
    say(f"  {state:9} statusLine")
