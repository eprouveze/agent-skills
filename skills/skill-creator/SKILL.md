---
name: skill-creator
description: "Author or validate a SKILL.md against the house schema. Use on 'create a skill', 'new skill', 'scaffold a skill', 'what's the skill schema', 'validate this skill', 'fix skill frontmatter'."
allowed-tools: Read, Write, Edit, Glob, Grep, Bash, AskUserQuestion
user-invocable: true
metadata:
  version: "1.0.0"
  author: Emmanuel Prouveze
  argument-hint: "[new <name> | validate <name|all>]"
  tags: [meta, skills]
---

# skill-creator — Author or Validate a Skill Against the Schema

Makes skill frontmatter and body conventions explicit and machine-checkable. `frontmatter-schema.json` (next to this file) is the single source of truth; the bundled `scripts/skill-structural-check.py` loads it rather than hardcoding a second copy.

**When to use:** Creating a new skill from scratch, or checking an existing skill's frontmatter and progressive-disclosure layout before shipping it.
**When NOT to use:** Judging whether a skill's prose instructions work well conceptually (use `skill-audit` for usage/seam audits).

## Phase 1: Schema

Read `frontmatter-schema.json` (if this table and the JSON ever disagree, `frontmatter-schema.json` wins):

| Field | Required | Type | Notes |
|---|---|---|---|
| `name` | yes | string | `^[a-z0-9]+(-[a-z0-9]+)*$`, must equal directory name |
| `description` | yes | string | <=240c target (`300c` hard cap), includes trigger phrases (`Use on ...` / quoted triggers) |
| `allowed-tools` | no | string\|array | Comma-separated or YAML list; recommended for least privilege |
| `user-invocable` | no | boolean | **Canonical key is hyphenated** — `user_invocable` (underscore) is deprecated |
| `disable-model-invocation` | no | boolean | Only for manual-only plumbing; note Antigravity hides skills with this set |
| `effort` | no | enum | `low` \| `medium` \| `high` |
| `context` | no | enum | `fork` on heavy read/audit skills |
| `metadata.version` | no | semver | e.g. `"1.0.0"` |
| `metadata.author` | no | string | Author or handle |
| `metadata.argument-hint` | no | string | Slash-command argument hint |
| `metadata.tags` | no | array | Grouping axis for scoped `/skill-audit` passes |
| `metadata.visibility` | no | enum | `generic` \| `personal` \| `meta` (proposed, never auto-written) |
| `metadata.repo_ready` | no | boolean | Only when `visibility: generic`; see [references/classification-and-evals.md](references/classification-and-evals.md) |

## Phase 2: Body Conventions

A well-formed `SKILL.md` body stays concise (`<=250` lines target, `500` lines hard cap; put bulky tables/templates in `references/*.md` and deterministic code in `scripts/`):

1. **H1 title:** `# /skill-name — one-line role`
2. **Role summary:** 2–4 sentences explaining what it does and why.
3. **When to use / When NOT to use:** Disambiguate from adjacent skills.
4. **Numbered phases or steps:** Procedure matching the task's natural decomposition.
5. **Fenced code examples:** Concrete CLI invocations, JSON payloads, or sample outputs.
6. **Cross-Harness Notes & Gotchas:** Document runtime differences (`Claude`, `Codex`, `Antigravity agy </dev/null`) and real failure modes.

## Phase 3: `new <name>`

1. Ask one question at a time: purpose, trigger phrases, required tools (`allowed-tools`), and whether it should be `user-invocable: true`.
2. Check that `<skills-dir>/<name>` does not already exist (directory or symlink).
3. Scaffold `<skills-dir>/<name>/SKILL.md` from Phase 1 + Phase 2 (`metadata.version: "1.0.0"`), moving large reference tables to `references/*.md` and scripts to `scripts/` with `chmod +x`.
4. Leave `metadata.visibility` unset until audited via `/skill-audit`.
5. Keep `~/.claude/skills/` and `~/.agents/skills/` synced if your setup maintains both; do **not** author cross-runtime commands in `.claude/commands/*.md` (Codex and Antigravity ignore it).

## Phase 4: `validate <name|all>`

Run the bundled structural checker directly:

```bash
python3 scripts/skill-structural-check.py --dir ~/.claude/skills --strict
python3 scripts/skill-structural-check.py --dir .agents/skills --json
# Safe automated fix ONLY for deprecated user_invocable -> user-invocable:
python3 scripts/skill-structural-check.py --dir ~/.claude/skills --fix-safe
```

Report exact violations per skill (`name != dir.name`, missing `SKILL.md`, `description` length/triggers, deprecated `user_invocable`, broken symlinks, or size warnings).

## Classification & Optional `evals/cases.md`

See [references/classification-and-evals.md](references/classification-and-evals.md) for the `generic` / `personal` / `meta` classification rubric, the 8-point `repo_ready` checklist, and the optional `evals/cases.md` regression format.

## Cross-Harness Notes

- **Claude Code:** Supports YAML frontmatter `allowed-tools`, `context: fork`, `user-invocable`, and `AskUserQuestion` during interactive scaffolding.
- **Codex:** Reads `.agents/skills/<name>/SKILL.md`; avoid `.claude/commands/*.md` and ask plain-text questions one at a time.
- **Antigravity (`agy`):** Reads `~/.gemini/.../skills` or `.agent/skills`; beware `disable-model-invocation: true` hides a skill in `agy`. Pass `</dev/null` on non-piped `agy -p` calls.

## Gotchas

- **Case-sensitive filename on macOS APFS:** Always name the file exact uppercase `SKILL.md`; `skill.md` works on case-insensitive macOS but breaks Linux runners and strict validators.
- **Description budget (`<=240` chars):** Exceeding 300 chars triggers listing truncation; keep triggers crisp and front-loaded.
- **Broken `references/` pointers:** Every `references/<file>.md` cited in `SKILL.md` must exist in the sibling `references/` folder.
