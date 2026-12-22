"""Add this repo's hooks (hooks/hooks.json) to the Claude Code settings.json."""
from common import decide, map_strings, read_json, remind_ignored, say, show_diff, write_json
from settings_json import is_ours, load


def wanted(ctx):
    hooks = read_json(ctx.repo / "hooks" / "hooks.json", {})["hooks"]
    return map_strings(hooks, lambda text: text.replace("${CLAUDE_PLUGIN_ROOT}", str(ctx.repo)))


def install(ctx):
    path, settings, ignored = load(ctx)
    changed = False
    for event, groups in wanted(ctx).items():
        have = settings.get("hooks", {}).get(event, [])
        ours = [group for group in have if is_ours(ctx, group)]
        if event in ignored:
            say(f"  ignored  {event}")
        elif ours == groups:
            say(f"  present  {event}")
        else:
            if ours:
                show_diff(ours, groups)
                if not decide(ctx, f"  Replace your {event} hooks from this repo with this version?",
                              ignored, event, risky=True):
                    continue
            settings.setdefault("hooks", {})[event] = [g for g in have if g not in ours] + groups
            say(f"  {'updated' if ours else 'added':8} {event}")
            changed = True
    if changed:
        write_json(path, settings)
    remind_ignored(ignored)


def uninstall(ctx):
    path, settings, _ = load(ctx)
    hooks = settings.get("hooks", {})
    removed = False
    for event in list(hooks):
        keep = [group for group in hooks[event] if not is_ours(ctx, group)]
        if len(keep) != len(hooks[event]):
            say(f"  removed  {event}")
            removed = True
            if keep:
                hooks[event] = keep
            else:
                del hooks[event]
    if not hooks:
        settings.pop("hooks", None)
    if removed:
        write_json(path, settings)
    else:
        say("  nothing to do")


def status(ctx):
    _, settings, ignored = load(ctx)
    for event, groups in wanted(ctx).items():
        ours = [g for g in settings.get("hooks", {}).get(event, []) if is_ours(ctx, g)]
        state = "ignored" if event in ignored else "present" if ours == groups else "differs" if ours else "missing"
        say(f"  {state:9} {event}")
