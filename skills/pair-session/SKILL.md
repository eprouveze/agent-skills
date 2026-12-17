---
name: pair-session
description: "AI pair programming between a primary builder and a second-model advisor (Codex, Gemini via agy, or DeepSeek) in Standard, Ping-Pong TDD, or Strong-Style modes. Use on 'pair-session', 'pair session', or 'ai pair programming'."
allowed-tools:
  - Bash
  - Read
  - Write
  - Edit
  - Glob
  - Grep
  - Agent
user-invocable: true
effort: high
metadata:
  author: Emmanuel Prouveze
  version: "1.1.0"
  last-updated: "2026-12-17"
  last-consolidated: "2026-06-04"
  tags: [coding, review, multi-llm]
---

# /pair-session — AI Pair Programming

Two AI models collaborate on non-trivial coding tasks: the **Primary Builder** (current session — Claude Code, Codex CLI, or Antigravity) orchestrates and edits files, while a **Second-Model Advisor** reviews, proposes, or alternates TDD turns. The human observes and can pause or redirect anytime.

Exact turn structures, advisor prompt templates, Q&A resume snippets, and session log templates live in [references/examples.md](references/examples.md).

## Usage

```text
/pair-session build <task>                      # Standard: Builder proposes/implements -> Advisor reviews
/pair-session build --style ping-pong <task>    # TDD: alternating test/implement turns
/pair-session build --style strong <task>       # Strong-Style: Advisor proposes -> Builder implements
/pair-session build --advisor gemini <task>     # Switch advisor (codex default | gemini | deepseek)
/pair-session pause | redirect <dir> | end
```

## Phase 1: Preflight & Context Setup

1. **Check task fit.** Skip pairing for trivial typos or single-function edits (2x token overhead without quality gain). Proceed when 2+ complexity signals hold (multi-file, architecture, security/auth, unfamiliar code, or explicit user request).
2. **Verify advisor CLI & auth (subscription first; avoid burning API keys on Codex):**
   ```bash
   # Codex (default) — ChatGPT subscription auth
   command -v codex >/dev/null && grep -q '"auth_mode": "chatgpt"' ~/.codex/auth.json
   # Gemini — Antigravity CLI (pass </dev/null on -p calls so agy never deadlocks on TTY)
   command -v agy >/dev/null && agy --version
   ```
   If `--advisor` is unavailable, try the alternate advisor or fall back cleanly with a visible warning.
3. **Initialize state** at `.context/pair-sessions/pair-$(date +%Y%m%d-%H%M%S).json`.
4. **Build Layer 1 Context Preamble once** (~300–500 words): summarize `.claude/brand.json`, first 80 lines of `.claude/project-intel.md`, and top 5 critical/high risks from `docs/memory/failure-atlas.md` (if present).

## Phase 2: Turn-Taking Loop

Use a two-layer context strategy so tokens stay bounded: **Layer 1** (preamble, cached once) + **Layer 2** (~200 words per turn: 20–30 lines around the edited symbol, diff, and callers). **Never** paste full unrelated files, lockfiles, or build artifacts.

### Standard Mode (Default)
1. **Builder proposes** approach + Layer 2 diff/context (`### BUILDER PROPOSES`).
2. **Advisor reviews** via read-only subprocess:
   - Codex: `codex exec -s read-only -c 'model_reasoning_effort="xhigh"' --json "<prompt>" </dev/null`
   - Gemini: `agy --model "${PAIR_AGY_MODEL:-gemini-3-pro}" -p "<prompt>" </dev/null`
   - Require one verdict: `APPROVE`, `CONCERNS`, `ALTERNATIVE`, or `QUESTION` (max 3 clarification Q&A turns via `codex exec resume <SID>`).
   - Display advisor output verbatim under `### ADVISOR REVIEWS` — **never editorialize**.
3. **Builder resolves & implements:** apply approved edits, or log disagreements (`### DISAGREEMENT LOGGED`: advisor suggestion, builder choice, rationale). Run type-check/lint/tests and report `git diff --stat`.

### Ping-Pong TDD & Strong-Style Modes
See [references/examples.md](references/examples.md) for the exact turn structures, advisor prompt template, and Q&A resume snippets.

## Phase 3: Completion & Summary

On completion or `/pair-session end`, write `pair-sessions/YYYY-MM-DD-<slug>.md` with summary, key decisions, advisor contributions, and `Knowledge Transferred` (`pattern` / `gotcha` / `technique` / `convention` / `tool` — template in [references/examples.md](references/examples.md)).

## Cross-Harness Portability

- Primary builder works identically from Claude Code, Codex CLI (`$pair-session`), or Antigravity (`agy`).
- Avoid pairing with the same model family on both sides when a distinct family is available.

## Gotchas

- **`agy -p "<prompt>"` without `</dev/null` hangs waiting for TTY stdin** on headless subprocess calls — always redirect stdin (`</dev/null`).
- **Codex auth drift mid-session:** OAuth can expire after 45+ minutes; if a turn errors on auth, pause and ask the user to run `codex login` rather than falling back to an API key.
- **Advisor monologue in Strong-Style:** cap advisor proposals at ~200 lines; ask it to compress before implementing.
- **Context bloat after turn 10:** summarize turns `1..N-5` into a rolling summary while preserving the last 5 turns verbatim.
- **Timeouts:** 300s per advisor call; 60m session auto-pause cap.

## Cross-References

- `/second-opinion` — single-turn independent code review (lighter than interactive pairing)
- `/codex-write` — one-shot bulk code generation delegation to Codex
- `/battle` — benchmark model combinations head-to-head
