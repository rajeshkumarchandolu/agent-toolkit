"""Claude Code memory: make the user CLAUDE.md import this repo's AGENTS.md (one added line).

This is the CLAUDE.md memory file, not auto memory (the notes Claude writes itself)."""
from common import say


def read(ctx):
    """Return (CLAUDE.md path, our line, the lines it holds)."""
    file = ctx.config_dir / "CLAUDE.md"
    line = f"@{ctx.repo}/AGENTS.md"
    return file, line, (file.read_text().splitlines() if file.exists() else [])


def install(ctx):
    file, line, lines = read(ctx)
    if line in lines:
        say("  nothing to do")
        return
    say(f"  added    {line}")
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text("\n".join(lines + [line]) + "\n")  # writes through a symlinked file


def uninstall(ctx):
    file, line, lines = read(ctx)
    if line not in lines:
        say("  nothing to do")
        return
    say(f"  removed  {line}")
    rest = [other for other in lines if other != line]
    if rest:
        file.write_text("\n".join(rest) + "\n")
    else:
        file.unlink()  # our line was all that was in it


def status(ctx):
    _, line, lines = read(ctx)
    say(f"  {'linked' if line in lines else 'missing':8} {line}")
