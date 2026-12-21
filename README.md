# agent-toolkit

Personal agent toolkit: skills, agents, hooks and MCP config I carry to every new machine and company.
It is a Claude Code plugin (`atk`) and its own marketplace (`rchandol`), and it has a script for installing by hand.

## What is in it

```
skills/  agents/    symlinks into third-party/ that I picked by hand
hooks/hooks.json    session hooks (superpowers, caveman, ponytail)
.mcp.json           MCP servers: context7, github, paper
AGENTS.md           imports Karpathy's guidelines (CLAUDE.md links to it)
rules/              ECC common and Java rules, kept for reference (Claude Code does not load a root rules/)
third-party/        git submodules of other people's work: see third-party/README.md
scripts/            statusline.sh and the installer code
install.py          manual installer
.claude-plugin/     plugin and marketplace manifests
```

## Install: pick one

**As a plugin.** The GitHub token is optional, and Claude Code asks for it when the plugin is enabled.

```
claude plugin marketplace add rajeshkumarchandolu/agent-toolkit
claude plugin install atk@rchandol
```

The plugin gives skills, hooks and MCP servers. It cannot give rules, the `AGENTS.md` import, a status line or the linked agents (see `known-issues.md`).

**By script.** Needs `python3` and `git`.

```
git clone --recurse-submodules https://github.com/rajeshkumarchandolu/agent-toolkit
./agent-toolkit/install.py
```

- It links skills and agents into `~/.claude`, imports `AGENTS.md` into your `CLAUDE.md`, adds the MCP servers (it asks for the GitHub token) and merges the hooks and status line into `settings.json`.
- It is safe to re-run, for example after `git pull`. It never overwrites a file of yours without asking, and it backs up `settings.json` before changing it.
- If the plugin is already installed, it adds only the `AGENTS.md` import and the status line.
- `--status` shows what is installed, `--uninstall` removes only what it added, `--yes` answers the safe questions.
- Anything you decline is remembered in `.install/` (not committed). Remove a name there to be asked again.

## Changing it

- Another tool besides Claude Code: add a folder like `scripts/harness-installation/claude/`.
- Third-party content: see `third-party/README.md` for how to update, modify or eject it.

Known limits: `known-issues.md`. MIT licensed, see `LICENSE`. Third-party projects keep their own licenses.
