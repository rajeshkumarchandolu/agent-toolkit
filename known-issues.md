# Known issues

## The plugin does not load the linked agents

**What:** installed as a plugin, `atk` loads its skills, hooks and MCP servers, but not the three
`cavecrew-*` agents in `agents/`. Installed by `./install.py`, they load.

**Why:** those files are symlinks into `third-party/caveman/`, and the plugin loader skips symlinked agent
files. It follows symlinked skill folders. This contradicts what Claude Code says about itself: its
`claude plugin validate` output states that a `--plugin-dir` session follows a symlink, and an installed
plugin follows one that points inside the plugin's folder. Ours all do. So this looks like an upstream bug.

**Checked (live `claude -p --verbose` session, init event):**

| Layout under `agents/` | Agents loaded |
|---|---|
| symlinked files (what we have) | none (on 2.1.204 and on the latest, 2.1.353) |
| real copies of the files | all 3 |
| a symlinked sub-folder, or a real sub-folder holding symlinks | none |
| `agents` itself a symlink to `third-party/caveman/agents` | all 3 |
| files listed under `agents` in `plugin.json` | all 3 |

**Not used on purpose:** the last three loading layouts are workarounds. `agents` as a symlink blocks agents
we write ourselves (it points into the submodule). The `plugin.json` list is a documented field, but it
replaces the `agents/` scan, so every agent file would need listing by hand. Copies fork upstream.

**What to do:** use `./install.py` if you want those agents. Agents written as real files in `agents/` are
not affected. Report it upstream with the table above as the repro, then delete this entry once
`claude plugin details atk` lists the `cavecrew-*` agents.

## What a plugin cannot provide

Claude Code plugins carry skills, agents, hooks, MCP servers and a few other components. They do not carry
rules, `CLAUDE.md`/`AGENTS.md` imports or a status line. Those need `./install.py`, which adds only the
`AGENTS.md` import and the status line when the plugin is already installed.
