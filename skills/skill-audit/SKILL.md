---
name: skill-audit
description: "Audit installed skills for usage, structure (broken symlinks, frontmatter schema), and handoff seams. Use on 'audit skills', 'skill audit', 'which skills are dead', 'check the skill graph', 'find seams'."
allowed-tools: Read, Glob, Grep, Bash, Agent
user-invocable: true
effort: high
metadata:
  version: "1.0.0"
  author: Emmanuel Prouveze
  argument-hint: "[skill-name | tag-group | all] [--mechanical-only]"
  tags: [meta, skills]
---

# /skill-audit — Usage, Structure, and Seams Across Installed Skills

Three layers of audit over your skill library: **usage** (did it fire), **structure** (is frontmatter well-formed and are symlinks intact), and **seams** (does what a skill produces actually reach downstream consumers). The first two are mechanical; the third is scoped LLM judgment.

**When to use:** Periodic skill hygiene checks, before/after skill refactors, or when pruning unused skills from context budgets.
**When NOT to use:** Validating one skill's frontmatter in isolation (use `skill-creator` for that lighter single-skill check).

## Phase 1: Orient (Resolve Scope)

Resolve the argument:
- Matches an installed skill name -> scope = that skill + its cross-references.
- Matches a `metadata.tags` value -> scope = every skill carrying that tag.
- `all` or omitted -> process Phase 3 one tag-group at a time rather than in one huge pass.

## Phase 2: Mechanical Signals (Always Run)

Run the bundled usage scanner (plus `skill-creator`'s structural checker if installed alongside this skill):

```bash
python3 scripts/skill-audit.py --json --days 30
python3 ../skill-creator/scripts/skill-structural-check.py --json
```

`skill-audit.py` reports firings, zero-fire delete candidates, aliased firings, foreign firings, and `broken_symlinks`. `skill-structural-check.py` checks frontmatter validity against `frontmatter-schema.json`, size budgets, and proposed visibility.

If `--mechanical-only` was passed, jump directly to Phase 4.

## Phase 3: Seam Audit (Scoped Only)

For each skill in scope, read its `SKILL.md` and extract:
- **Produces:** files, reports, or state it writes.
- **Declares upstream:** prerequisites expected before running.
- **Declares downstream:** cross-references or expected follow-up commands.
- **Transports:** MCP servers vs native CLI equivalents (`gh`, `vercel`, `stripe`, `curl`, native Read/Write/Bash) so headless runs do not break silently when MCP connectors are absent.

Flag **SEAM** (producer output never consumed downstream), **ADAPTER-GAP** (declared handoff with no adapter/format step), or **MCP-SEAM** (MCP tool used where a portable CLI exists). Grade **High** (silent data loss) / **Medium** (partial propagation) / **Low** (cosmetic).

## Phase 4: Report

Write to `docs/skills/audit-reports/<ISO-date>[-<scope-slug>].md` (or summarize in chat if read-only):
1. **Mechanical findings** — broken symlinks, zero-fire candidates, frontmatter violations.
2. **Seam findings by severity** — High -> Medium -> Low.
3. **Proposed visibility classifications** — `generic` / `personal` / `meta` table (never auto-written into frontmatter).

## Phase 5: Route Findings (Never Auto-Delete)

- **Low-risk fixes:** Repoint broken symlinks or run `skill-structural-check.py --fix-safe` (`user_invocable` -> `user-invocable`).
- **Zero-fire candidates:** Propose archival for human approval — never auto-delete skills.
- **Seam gaps:** Propose targeted edits or open follow-up tasks.

## Cross-Harness Notes

- **Claude Code:** `scripts/skill-audit.py` scans Claude Code session JSONL logs under `~/.claude/projects/**/*.jsonl`.
- **Codex / Antigravity (`agy`):** Usage log scanning targets Claude Code transcripts (`--projects-dir`), while `skill-structural-check.py --dir <skills-path>` audits any `.agents/skills` or Antigravity skill tree. Pass `</dev/null` on non-piped `agy -p` calls.

## Gotchas

- **Multi-machine & alias false-zeros:** `skill-audit.py` only sees transcripts on the current machine; skills invoked via aliases or on other hosts appear under `aliased` or `zero_fires` — verify before archiving.
- **Never write visibility blindly:** Report `metadata.visibility` proposals for human confirmation instead of mutating skill files automatically.
