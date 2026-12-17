---
name: plan
description: "Research-first planning: explore the codebase in parallel, ask clarifying questions, and write a structured plan to docs/plans/. Use on 'plan this feature', 'how should we approach...', or before multi-file changes."
allowed-tools: Read, Glob, Grep, Bash, Agent, AskUserQuestion, TodoWrite
user-invocable: true
effort: high
metadata:
  author: Emmanuel Prouveze
  version: "2.2.0"
  last-updated: "2026-12-17"
  last-consolidated: "2026-06-06"
  filePattern: "docs/plans/**"
---

# /plan — Research-First Task Planning

Transform feature requests, bug reports, or architectural ideas into research-grounded implementation plans (`docs/plans/YYYY-MM-DD-<type>-<slug>-plan.md`). Core rule: **80% research and design, 20% execution.**

Skip for trivial single-file edits or pure Q&A. Required plan template, detail levels, and quality checklist live in [references/report-templates.md](references/report-templates.md).

## Optional Multi-LLM Offload

If `.claude/llm-mode.json` sets `"mode": "multi"` (and this session is NOT running inside Antigravity `agy`), you may offload Track A/C codebase scanning to `agy -m "${PLAN_MODEL:-gemini-3-pro}" -p "..." </dev/null` or `codex exec -s read-only`. Always spot-check 2–3 cited paths against the real tree before baking them into plan steps, and fall back to inline subagents if delegation fails.

## Planning Process

### Phase 0: Idea Refinement
1. Check `docs/plans/` and `docs/brainstorms/` (if present) for prior specs or answered decisions.
2. Check `docs/solutions/` and `docs/decisions/log.md` for relevant past fixes/constraints.
3. Gauge risk (auth, payments, migrations, external APIs, secrets). If vague, ask 1–2 concise questions before launching research.

### Phase 1: Parallel Research
Run these independent tracks concurrently (via subagents in Claude Code, or parallel tool/subprocess passes in Codex CLI / Antigravity):
- **Track A (Codebase exploration):** Affected files, existing conventions, callers, tests, technical debt (return real file paths + excerpts).
- **Track B (Learnings & decisions):** Search `docs/solutions/`, `docs/decisions/`, `docs/memory/failure-atlas.md`, and `.claude/project-intel.md` (if present) for prior constraints and gotchas.
- **Track C (Dependencies):** Check `package.json` / `pyproject.toml` versions and external API contracts when integrations change.
- **Phase 1.5 (External web research, conditional):** Run web search only for high-risk topics, new libraries, or genuine design uncertainty.

### Phase 2: Clarifying Questions
Before writing the plan, ask only questions that materially alter scope, priority, constraints, or architecture tradeoffs (use `AskUserQuestion` in Claude Code, or numbered plain-text questions in Codex/Antigravity). Skip if already crisp.

### Phase 3–4: Write the Plan
Match detail to scope (**Minimal** 3–5 files, **Standard** 5–15 files, **Comprehensive** 15+ files) and write `docs/plans/YYYY-MM-DD-<type>-<name>-plan.md` using [references/report-templates.md](references/report-templates.md):
- **Frozen `## Why` block at top:** `THE GRADER MUST NOT BE WRITABLE BY THE GRADED` — never weaken or reinterpret during implementation.
- **PR-sized steps:** Each step must be reviewable in one sitting and carry a runnable `**Validation:**` command or observable check.
- **Track steps** in `TodoWrite` (or session checklist) for execution visibility.

### Phase 4.5 & 5: Spec-Flow Check & Approval
- For Standard/Comprehensive plans, run a fresh adversarial spec-flow pass (edge cases, error states, missing wiring) and patch gaps in place.
- Present the summary and next choices (**Approve**, **Adjust**, **Deepen research**, **Shelve**). **Do NOT code before approval** unless the user asked for end-to-end execution.
- Recommend `/evaluate-plan` before coding non-trivial plans.

## Gotchas

- **Hallucinated paths from delegated CLIs:** Always verify cited paths exist before writing them into steps.
- **Self-delegation deadlock:** Never launch `agy` from inside an Antigravity session, and always pass `</dev/null` on bare `agy -p` calls.
- **Vague steps:** `"Implement feature"` is not a step — name exact files, changes, dependencies, and validation commands.
