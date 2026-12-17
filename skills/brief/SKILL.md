---
name: brief
description: "Session briefing with project-aware context loading and spaced repetition. Loads project-intel, failure atlas, and decisions before starting work. Use at session start or on 'brief', 'brief me', 'catch me up'."
allowed-tools: Read, Glob, Grep, Bash
user-invocable: true
effort: medium
metadata:
  author: Emmanuel Prouveze
  version: "0.2.0"
  last-updated: "2026-12-17"
  last-consolidated: "2026-06-04"
---

# /brief — Project-Aware Session Briefing

Generate a synthesized pre-task briefing so the session knows what the project IS, how it works, recent decisions, and pitfalls to avoid before touching code. Works in Claude Code, Codex CLI, and Antigravity (`agy`).

## Optional Delegation Mode (`multi`)

If the project has `.claude/llm-mode.json` with `"mode": "multi"`, you may delegate heavy doc reading to a secondary CLI (such as Antigravity `agy`) and synthesize the result. If the file is missing, mode is `"single"`, or delegation fails, run the Standard Path silently.

```bash
# Piping stdin keeps `agy` non-interactive; for bare -p calls without stdin, pass </dev/null
cat <<'EOF' | agy -m "${BRIEF_MODEL:-gemini-3-pro}" -p "" @.claude/project-intel.md @docs/ > .brief-temp.md 2>/dev/null
You are a research analyst. Output a concise Pre-Task Briefing:
1. WATCH OUT — past mistakes, forbidden patterns, known issues
2. HARD CONSTRAINTS — non-negotiable rules
3. PROJECT CONTEXT — what this project IS, stack, capabilities
4. STRATEGIC CONTEXT — goals, audience, positioning
5. RELATED WORK — overlapping content, features, or code
6. RECOMMENDATIONS — specific next checks
Cite source file paths. Omit empty sections.
EOF
```

Spot-check 2–3 cited paths, enrich with current context, present the summary, and delete `.brief-temp.md`.

## Standard Load Order

Execute reads in parallel where possible:

### Tier 1 — Always Load
1. **Project intel** — `.claude/project-intel.md` in the current project. If missing, flag: `"No project-intel.md — operating with limited project context."`
2. **Failure atlas / known issues** — `docs/memory/failure-atlas.md` or `docs/known-issues.md` if present.
3. **Project instructions** — `CLAUDE.md`, `.claude/CLAUDE.md`, or `AGENTS.md` for repo rules.
4. **Feedback / memory files** — any project memory index if present.

### Tier 2 — Project History
5. **Decisions log** — `docs/decisions/log.md` (last 10 entries).
6. **Recent session topics** — `docs/sessions/topics/*.md` if present.
7. **Deferred actions** — `docs/deferred-actions.md` if present.

### Tier 3 — Multi-Project Workspaces (optional)
8. **Sibling project indices** — project capabilities, topic graphs, or last-session timestamps if the workspace maintains them.

## Project Detection

1. If CWD is inside a project directory -> use that project.
2. If CWD is a multi-project root -> ask which project to brief.
3. If the user named a project -> load that project.
4. Otherwise -> ask which project to focus on.

## Ranking & Spaced Repetition

Rank candidate items with:
```text
score(item) = utility * recency * relevance * (1 - suppression)
```

| Dimension | Weights |
|---|---|
| **Utility** | Relevant mistake `1.0`, recent decision `0.9`, action due <=48h `0.85`, low-confidence topic `0.7`, cross-project opportunity `0.5` |
| **Recency** | Today `1.0`, this week `0.8`, this month `0.5`, older `0.2` |
| **Relevance** | Current project `1.0`, active sibling `0.5`, universal `0.3` |
| **Suppression** | Surfaced last session `0.8`, 2 sessions ago `0.4`, 3+ sessions ago `0.0` |

Suppression keeps repeated boilerplate warnings from drowning out fresh changes every session.

## Output Format

Synthesize in under ~250 words; return **at most 10 items** total across all sections and omit empty sections. Never dump raw files.

```markdown
## Session Briefing — YYYY-MM-DD

### Project: <name>
<One-line summary from project-intel: purpose, stack, current state>

### Mistakes to Avoid
- **<trigger>** -> <prevention rule> _(from: <evidence path>)_

### Since Last Session
- <decision/change>: <what> because <why>

### Expiring Soon
- <deferred action> due <date>: <description> (flag OVERDUE prominently)

### Confidence Gaps
- <topic>: <what is uncertain and how to verify>

### Cross-Project Opportunities
- <project A> could reuse <capability> from <project B>

### Context
- <top 3 relevant session topic summaries>
```

## Documentation Discovery (When `project-intel.md` Is Missing)

1. Glob `docs/**/*.md` and `content/**/*.md`.
2. Read `CLAUDE.md` / `AGENTS.md` for conventions.
3. Check `docs/feedback/`, `docs/content-review/`, and `docs/plans/`.
4. Inspect `.claude/skills/` or `.agents/skills/` for local workflows.
5. Note that `.claude/project-intel.md` is missing and offer to create one.

## Gotchas & Anti-Patterns

- **Dumping raw file contents:** `/brief` exists to synthesize state, not concatenate files.
- **Inventing absent files:** Skip missing Tier 2/3 files quietly; flag only missing `project-intel.md`.
- **Headless `agy` hangs:** Never run bare `agy -p "..."` without stdin (`</dev/null` or piped input).
