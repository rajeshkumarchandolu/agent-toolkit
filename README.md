# agent-toolkit

My personal agent toolkit: the skills, agents, hooks and MCP servers I carry to every new machine and company, in one place.
It is a Claude Code plugin (`atk`), its own marketplace (`rchandol`), and it has a script for installing by hand.

## What is in it

- **Skills:** workflow, debugging, review and test-first skills from [superpowers](https://github.com/obra/superpowers), terse-output skills from [caveman](https://github.com/juliusbrussee/caveman), more skills from [ponytail](https://github.com/DietrichGebert/ponytail), design skills from [ui-ux-pro-max](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill), and Karpathy's coding guidelines.
- **Agents:** the three `cavecrew-*` helper agents, and `ux-designer`, my own product designer that designs in Penpot (local, free, needs Docker) or Paper. Its setup and limits are in `known-issues.md`. And `backend-developer`, which collects your inputs per module and builds an API as a modular monolith, using the `multi-db-designer` skill and a stack skill (today `go-modular-api-server`).
- **Hooks:** session hooks for superpowers, caveman and ponytail, and a guard that blocks `Co-Authored-By` lines and "Generated with" footers in commit messages and PR text (`hooks/block-attribution.sh`).
- **MCP servers:** context7, github, paper, penpot.
- **Also:** a status line, `AGENTS.md` (imports the Karpathy guidelines), and ECC's Java rules kept for reference.

Other people's work is pulled in as git submodules (`third-party/`) and linked into `skills/` and `agents/`, never edited in place. `third-party/README.md` lists each source, license and pinned commit.

```
skills/  agents/    symlinks into third-party/, plus agents and skills written here (ux-designer, backend-developer, go-modular-api-server, multi-db-designer)
hooks/              hooks.json (session hooks, commit-message guard) and the guard script
.mcp.json           MCP servers
AGENTS.md           imports Karpathy's guidelines (CLAUDE.md links to it)
rules/              ECC common and Java rules, kept for reference (Claude Code does not load a root rules/)
third-party/        git submodules of other people's work
scripts/            status line, the local Penpot stack, and the installer code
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
