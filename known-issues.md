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

## The ux-designer agent and Penpot

**Needs:** Docker with at least 3 GB of memory and 2 CPUs. On 2 GB, Penpot 2.20's backend is killed for memory
and `localhost:9001` never loads. The whole stack uses about 1.5 GB.

**One manual step per session.** Penpot's MCP reaches a design only through an open browser tab. You log in,
check Account > Integrations > MCP is Enabled, and click `MCP server > Connect`. After any Docker restart,
reload the tab (Cmd+Shift+R) and connect again. There is no headless way.

**Only one design at a time, and the tab must stay visible.** The connection is one tab showing one file, so do
not run two ux-designer sessions against one Penpot at once. A hidden or occluded tab gets suspended by the
browser: drawing stalls ("plugin tab appears to be suspended") until you click it. A busy machine makes it slow.

**The agent cannot see what it draws.** `export_shape` needs Penpot's exporter container (headless Chromium),
which is left out to save memory, so there are no screenshots and no multi-scale PNG export. The agent reads
shapes back and checks bounds; you review the result in the browser. Icons and other vectors export as SVG
(see the agent); raster images at 2x/3x need Penpot's own export or the exporter. `file.export()` in the
plugin API fails; a whole-file `.penpot` export works through the backend API.

**Images you supply:** `import_image` reads the MCP container's files. Put images in `~/.penpot-workspace/import`
(mounted there as `/import`).

**Paper:** needs Paper Desktop open. The free plan allows about 100 MCP calls a week, so a full run stops
partway. The agent's Paper path (`create_file`, `open_file`, `create_page`) is written from the tool list and
has not been tested.

**Not yet measured:** a full second run with the speed and error rules added to the agent. The first Home-only
run took about 45 minutes (113 Penpot calls, 10 failed, mostly the slow browser tab).
