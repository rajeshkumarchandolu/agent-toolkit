# third-party

Upstream repos, pulled in as git submodules. Their content is linked into the root `skills/`, `agents/` and `rules/` folders (see "Linked content"). Do not edit anything inside these folders.

## Repos

| Folder | Source | License | Pinned commit | Why added | Status |
|---|---|---|---|---|---|
| `superpowers` | https://github.com/obra/superpowers | MIT | `522986d` (v7.1.0) | Core workflow skills | tracked |
| `ui-ux-pro-max-skill` | https://github.com/nextlevelbuilder/ui-ux-pro-max-skill | MIT | `3e3f09b` (v2.15.0-178) | Palette, type and style data used by the `ux-designer` agent | tracked |
| `andrej-karpathy-skills` | https://github.com/multica-ai/andrej-karpathy-skills | MIT (README and plugin.json only, no LICENSE file) | `2c60614` | Coding guidelines, referenced from the root `AGENTS.md` | tracked |
| `caveman` | https://github.com/juliusbrussee/caveman | Apache-2.0 | `c5fea1e` (v5.1.0-4) | Terse-output skills and agents | tracked |
| `ponytail` | https://github.com/DietrichGebert/ponytail | MIT | `c018488` (v4.2.0-367) | Skills, hooks and a status line | tracked |
| `ECC` | https://github.com/affaan-m/ECC | MIT | `6dbeeef` (v2.2.3-2816) | Java rules only | tracked |

Status values: `tracked` (submodule follows upstream), `ejected` (copied into `skills/`, record base commit, PR link and reason here), `forked` (submodule URL repointed to our fork).

## Update

```bash
git submodule update --remote --merge   # fetch newer upstream commits
git diff --submodule                    # review what changed
git add third-party && git commit       # record the new pinned commits, update the table above
```

After an update, re-check that every linked path still exists (`find skills agents rules -xtype l` prints broken links).

## Modify

Never edit inside `third-party/`. To change an upstream file:

1. Open a pull request upstream.
2. While it is pending, eject: copy the files (without `.git`) into `skills/`, then
   `git submodule deinit -f third-party/<name>`, `git rm -f third-party/<name>`, `rm -rf .git/modules/third-party/<name>`.
   Remove its links, and record the base commit, PR link and reason in the table.
3. If upstream stalls, fork on GitHub and repoint: `git submodule set-url third-party/<name> <fork-url>` then `git submodule sync`.

Never keep the same skill in both `skills/` and `third-party/`, or it loads twice.

## Linked content

Relative symlinks from the root into the submodules. Skills are linked per repo, all or none, because sibling skills call each other with `../<sibling>/...`.

| Root path | Source | Count |
|---|---|---|
| `skills/<name>` | `superpowers/skills/*` | 15 |
| `skills/<name>` | `ui-ux-pro-max-skill/.claude/skills/*` (note the `.claude` folder) | 7 |
| `skills/<name>` | `andrej-karpathy-skills/skills/*` | 1 |
| `skills/<name>` | `caveman/skills/*` that contain a `SKILL.md` (not `generated/`, `native/`) | 22 |
| `skills/<name>` | `ponytail/skills/*` that contain a `SKILL.md` (not `plugin.json`) | 7 |
| `agents/<name>.md` | `caveman/agents/cavecrew-{builder,investigator,reviewer}.md` (the rest of `caveman/agents/` is tooling, not linked) | 3 |
| `rules/common` | `ECC/rules/common` (base rules the Java files extend) | 10 files |
| `rules/java` | `ECC/rules/java` (Java only; stored here for reference; Claude Code does not auto-load a root `rules/` folder) | 5 files |
| `AGENTS.md` | Real file that imports `@third-party/andrej-karpathy-skills/CLAUDE.md`; root `CLAUDE.md` is a soft link to it | 1 |

