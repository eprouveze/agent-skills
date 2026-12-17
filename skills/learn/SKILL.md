---
name: learn
description: "Capture session learnings into persistent project memory and deterministic gates. Use after finishing a feature or bug fix, or on 'what did we learn', 'capture this', 'remember this', 'that worked', 'it's fixed'."
allowed-tools: Read, Write, Edit, Glob, Grep, Bash, Agent, AskUserQuestion
user-invocable: true
effort: medium
metadata:
  version: "2.2.0"
  author: Emmanuel Prouveze
---

# /learn — Compound Knowledge Capture

Extract patterns, decisions, and solutions from the current session so future sessions resolve recurring problems in minutes — or eliminate them altogether via deterministic gates.

## The Deterministic Gate Routing Rule (Apply First)

Before writing any new rule or memory line, ask: **Can this lesson be enforced deterministically (git hook, linter, schema check, automated test)?**
- **YES:** Implement the test, schema check, or hook directly (or file an engineering task if out of scope). Never pile on passive rule prose for checkable invariants.
- **NO** (judgment, taste, or architectural context): Document in `docs/solutions/<category>/<slug>.md` or draft a concise rule.

## Multi-LLM & Context Check (Step 0)

1. **Context pressure >=80% (Compact-Safe Mode):** Run single-pass extraction directly from the conversation and write a minimal solution doc without spawning subagents.
2. **Optional multi-LLM offload:** If using a cheaper context CLI (`agy`) for initial log/path scanning, extract Context Analysis and Related Docs in one non-interactive pass (`agy -p "<prompt>" </dev/null > .agy_temp_learn.md`), verify every cited path against disk, and keep final Solution Extraction and Prevention Strategy in the primary session.

## Procedure

1. **Analyze (A–E):** Identify problem type/symptoms (A), root cause & key code changes (B), related `docs/solutions/` & `docs/decisions/log.md` (C), deterministic gate vs prevention strategy (D), and category (E). Run parallel subagents in Claude Code, or inline in Codex/Antigravity.
2. **Assemble ONE Solution Doc:** Write `docs/solutions/<category>/<descriptive-name>.md` using the schema and categories in [references/solution-template.md](references/solution-template.md). If a closely matching solution exists, update it instead of creating a duplicate.
3. **Update Logs:** Append significant decisions to `docs/decisions/log.md` and session summary to `docs/sessions/log.md` (create or skip gracefully if the repo does not maintain those logs).
4. **Gate-First Rule Check:** Never append to `CLAUDE.md` / `AGENTS.md` if a test or hook handles it; ask user approval before adding judgment-based instruction lines.
5. **Summarize:** Report the created/updated solution path, decisions logged, prevention measures/gates, and modified files.

**Nothing novel learned?** Skip creating a `docs/solutions/` file and report that no reusable lesson warranted persistence.

## Cross-Harness Notes

- **Claude Code:** Run Steps A–E via parallel `Agent` calls when context is healthy, or inline under high context usage.
- **Codex:** Perform Steps A–E inline in a single pass and write `docs/solutions/<category>/<slug>.md` directly.
- **Antigravity (`agy`):** Use `research` subagent or `agy -p "<prompt>" </dev/null` for Step 1 scanning; always verify returned file paths before citing them.

## Gotchas

- **Verify cited paths from delegated runs:** Never copy file paths returned by external summaries into `docs/solutions/` without confirming they exist in the repository.
- **Don't interrupt mid-task:** Wait until the feature or bug fix is verified working before running `/learn`.
- **Keep `AGENTS.md` / `CLAUDE.md` lean:** Passive rules rot and compete for attention; prefer `tests/` or `.githooks/`.
