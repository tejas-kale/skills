# skills

Tejas's agent skills, and the single source of skills for Claude Code on the host, the Claude Code container and the Pi container.

## Layout

```
skills/<group>/<name>/   every skill for every agent (host and containers), grouped by topic:
                         analytics, engineering, thinking, writing, workflow, misc
host/<name>/     Mac-only skills (agweb, macos-disk-cleanup, german-shopping-receipts, apple-testflight); never mounted into containers
manifest.tsv     one row per skill copied from an upstream: name, repo, path, commit
scripts/refresh  checks the layout, links skills into the agent dirs, bumps and adds upstream skills
licenses/        upstream licence texts
global/          my instructions for every agent and project: AGENTS.md, and CLAUDE.md, which imports it
```

`global/` is linked by hand, not by `scripts/refresh`:
- `~/.agents/AGENTS.md` -> `global/AGENTS.md`
- `~/.claude/CLAUDE.md` -> `global/CLAUDE.md` (imports `@~/.agents/AGENTS.md`)
- `~/.codex/AGENTS.md` -> `global/AGENTS.md`
- `~/.gemini/config/AGENTS.md` -> `global/AGENTS.md` (and `~/.gemini/GEMINI.md` if needed for legacy CLI)

Paste `global/AGENTS.md` into the Claude Chat and Cowork instructions after changing it; they cannot read files.

A skill dir holds a `SKILL.md` whose `name:` matches the dir name. A name may exist once across `skills/` and `host/`.

Skills without a manifest row are mine. Rows are skills copied from an upstream (see Credits). The copy is verbatim except for the local edits listed below, and `commit` is the upstream commit the copy is based on.

## Using the checkout

- Host: run `scripts/refresh`. It symlinks every dir in `skills/<group>/` and `host/` into `~/.claude/skills`, `~/.agents/skills`, `~/.gemini/config/skills` (Antigravity app) and `~/.gemini/skills` (Antigravity CLI). It never replaces a real file or dir, or a symlink that points outside this checkout: it reports a conflict, carries on and exits non-zero. It removes links into this checkout whose skill is gone, and touches nothing else. Override the target dirs with `SKILL_LINK_DIRS` (colon-separated).
- Containers: the wrappers in `~/Code/config` mount `skills/` (not the repo root, not `host/`) read-only: at `~/.claude/skills` in the Claude container and `~/.pi/agent/skills` in the Pi container. A new skill is live in the next session, with no image rebuild. `SKILLS_DIR` overrides the mounted path.

## Refresh

```
scripts/refresh                              check manifest.tsv and the skill dirs, then link
scripts/refresh --bump <name|all> [ref]      merge upstream changes into the copies
scripts/refresh --add <group>/<name> <owner/repo> <path-in-repo> [ref]
```

`--bump` fetches the upstream repo and merges per file with `git merge-file`: base is upstream at the commit in the manifest, ours is the copy here, theirs is upstream at the new ref (default: the latest `vX.Y.Z` tag, else the default branch). My local edits survive. Files added upstream are added, files removed upstream are removed unless I edited them. The manifest records the new commit. It prints what updated cleanly, what was unchanged and what conflicted; conflicting files keep `<<<<<<<` markers to resolve by hand, and the exit status is non-zero. It never commits: review `git diff`, then commit.

`--add` copies one more upstream skill into `skills/<group>/<name>` and adds its row.

## Local edits on upstream copies

- `writing-for-agents/SKILL-MECHANICS.md`: a "Procedural anchor" section and a changed intro sentence.
- `grilling/SKILL.md`: ask each round through the harness's structured question tool when there is one (`AskUserQuestion`, `ask_user_question`).
- `ask-matt/SKILL.md`, `ask-matt/PHASE-BOUNDARIES.md`: `/handoff` replaced by `/bye` (transfer).
- `prototype/UI.md`: step 5 runs `ui-smells` on every variant before hand-over.

## Credits

- [mattpocock/skills](https://github.com/mattpocock/skills) (MIT, `licenses/mattpocock-skills.LICENSE`): the `engineering`, `productivity` and `misc` skills at v1.3.1, except `git-guardrails-claude-code` and `handoff` (replaced by `threads` and `bye`).
- [ayghri/i-have-adhd](https://github.com/ayghri/i-have-adhd) (MIT, `licenses/i-have-adhd.LICENSE`): `i-have-adhd`.
- [docwriter-org/plain-writing-skill](https://github.com/docwriter-org/plain-writing-skill) (MIT, `licenses/plain-writing-skill.LICENSE`): `plain-writing`.
- [janestreet/agent_skills](https://github.com/janestreet/agent_skills) (MIT, `licenses/janestreet-agent_skills.LICENSE`): `socratic-tutor`.
- [marimo-team/marimo-pair](https://github.com/marimo-team/marimo-pair) (Apache-2.0, `licenses/marimo-pair.LICENSE`): `marimo-pair` and `retro-marimo-pair`.
- `show-me` is adapted from [humanlayer/skills](https://github.com/humanlayer/skills): ASCII output in place of Mermaid and HTML.
- `evals` distils the method of *Evals for AI Engineers* (Shreya Shankar and Hamel Husain, O'Reilly, 2026). The text, the examples and `scripts/evalstats.py` are written here; no text of the book is copied.
- `explain` takes its idea and its page patterns from [html-effectiveness](https://thariqs.github.io/html-effectiveness/) (Anthropic, Apache-2.0). The template, the scripts and the house style are written here; `PATTERNS.md` links to those examples.
