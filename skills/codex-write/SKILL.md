---
name: codex-write
description: "Delegate heavy code generation (50+ lines, boilerplate, tests, refactors) to Codex CLI while orchestrating and reviewing. Use when asked to 'codex write', 'codex-write', or offload bulk coding."
allowed-tools: Bash, Read, Edit, Write, Glob, Grep
user-invocable: true
effort: medium
metadata:
  author: Emmanuel Prouveze
  version: "2.0.0"
  last-updated: "2026-12-17"
  last-consolidated: "2026-06-04"
---

# /codex-write — Codex CLI Code Delegation

You are the Lead Engineer. Codex is your Developer:
1. **Architect** — decide what needs to be built and how it fits the codebase.
2. **Delegate** — hand Codex a precise, pattern-anchored prompt.
3. **Review** — verify the diff meets project standards across 4 layers.
4. **Fix** — surgically resolve minor issues directly rather than re-prompting Codex.

Prompt template, 4-layer verification commands, fallback cascade, and report format live in [references/prompt-and-verification.md](references/prompt-and-verification.md).

## When to Use / Skip

- **Delegate:** New components/pages, repetitive test suites, API route scaffolding, clear before/after refactors, migration scripts, data transformation utilities (50+ lines).
- **Keep local (do NOT delegate):** Architectural design, security-sensitive code (auth, payments, secrets), subtle multi-module business logic, or surgical edits (<20 lines).

## Multi-LLM Mode Check

1. Check `.claude/llm-mode.json` — if `"mode": "multi"` (or absent in interactive use when Codex is explicitly invoked), proceed with Codex delegation.
2. If `"mode": "single"` or Codex is unavailable, write the code directly.

## Execution Flow

### Step 0: Load Project Context
Read `.claude/brand.json` (stack/conventions/terminology), `docs/memory/failure-atlas.md` (matching trigger/prevention rules), and recent `tail -80 docs/decisions/log.md` if present. Read existing reference files that the new code should imitate — pasting one concrete example file is the highest-leverage part of the prompt.

### Step 1: Pre-Flight Checks
```bash
git status --porcelain 2>/dev/null | head -5   # require clean working tree
codex --version 2>/dev/null || echo "CODEX_NOT_FOUND"
git rev-parse HEAD                             # safety rollback point
```
- **Dirty tree:** Stop and ask the user to commit/stash before delegating so edits don't mix.
- **Codex unavailable:** Fall back silently to writing the code directly.

### Step 2: Build & Execute Prompt
Construct the structured prompt from [references/prompt-and-verification.md](references/prompt-and-verification.md), then execute:
```bash
MODEL="${CODEX_WRITE_MODEL:-gpt-5.5}"
GIT_COMMON="$(git rev-parse --git-common-dir 2>/dev/null)"
codex exec -m "$MODEL" -s workspace-write ${GIT_COMMON:+--add-dir "$GIT_COMMON"} - <<'PROMPT_EOF' 2>&1 | tee .codex_output.log
<structured prompt>
PROMPT_EOF
```
- Always use stdin (`-`) for prompts >2,000 chars.
- Never pass `-s danger-full-access` unless the user explicitly asks; never override subscription auth with raw API keys.

### Step 3: 4-Layer Verification & Fallback
Verify (1) non-zero exit code, (2) `git diff --stat` / `git diff` scope, (3) type-check/tests, and (4) line-by-line review for security and conventions.
- Fix minor issues directly with file edits; **never re-run Codex to fix Codex output**.
- If output is unusable (empty diff, >3x expected files, >10 type errors, security issues), revert cleanly (`git checkout -- . && git clean -fd`) and write directly.

## Gotchas & Anti-Patterns

- **Dirty tree mixes edits:** Always require a clean tree before `workspace-write`.
- **Unbounded file creation:** `workspace-write` can add adjacent files; inspect `git status` and `git diff --stat`.
- **Delegation without reading patterns first:** Invented conventions cost more time to clean up than writing directly.
- **Worktree gitdir access:** Pass `--add-dir "$(git rev-parse --git-common-dir)"` when running inside a `git worktree` so sandboxed writes succeed.
