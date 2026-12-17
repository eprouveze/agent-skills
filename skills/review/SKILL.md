---
name: review
description: "Multi-model code review (primary agent + independent cross-family CLI reviewer) with P1/P2/P3 triage. Use on 'review this', 'check my code', 'is this ready?', or after a feature."
allowed-tools: Read, Glob, Grep, Bash, Agent, TodoWrite
user-invocable: true
context: fork
effort: high
metadata:
  version: "1.0.0"
  author: Emmanuel Prouveze
---

# /review — Multi-Model Code Review with Priority Triage

Review code changes for design, security, correctness, and edge cases using 5 structured review lenses plus an independent cross-family CLI reviewer, outputting deduplicated `P1` / `P2` / `P3` findings. (Run tests, build, and type checks separately.)

All 5 lens checklists, perspective/scenario tables, and the Report Template live in [references/review-lenses.md](references/review-lenses.md).

## Workflow

### Step 0: Load Project Conventions

```bash
cat .claude/brand.json 2>/dev/null || echo "NO_BRAND_CONFIG"
```

If `.claude/brand.json` exists and defines `review_checks`, augment the standard lenses with those repo-specific rules; otherwise apply the universal lenses plus any rules documented in `CLAUDE.md` / `AGENTS.md`.

### Step 1: Identify What Changed (Read Every Changed File in Full)

Run the bundled `scripts/diff-inventory.py` first for a deterministic summary (changed files vs `merge-base(origin/main, HEAD)` + uncommitted edits, diffstat, modified symbols, test twins), then read every changed file in full:

```bash
python3 scripts/diff-inventory.py [--base origin/main]
git diff --name-only "$(git merge-base origin/main HEAD)"
git log origin/main..HEAD --oneline
```

### Step 2: Internal Review Lenses & Exploitability Triage

- **Scope sizing:** Small (1–3 files) -> evaluate all 5 dimensions inline; Medium (4–10 files) -> 2–3 parallel agents (read files in full, avoid snippet-only skims); Large (10+ files) -> all 5 dimension agents in parallel.
- **Exploitability Triage Gate (required before any P1/P2 security finding):** Verify all three:
  1. **Concrete source:** Exact attacker-controlled input (param, body, header, webhook, untrusted file/URL).
  2. **Real missing boundary:** Auth, RLS, or sanitization absent across the entire call chain (middleware, route, DB).
  3. **Demonstrable impact:** Concrete outcome (data exfiltration, privilege escalation, unauthorized spend/mutation) — otherwise downgrade to `P3` or drop.

### Step 2.5: Launch Cross-Family External Reviewer

Send the full diff (`git diff "$(git merge-base origin/main HEAD)"`) to a second model family different from `AUTHOR` (e.g., if Claude authored the branch, run OpenAI Codex CLI or Antigravity `agy`; if Codex authored it, run Claude or `agy`):

```bash
# Example A: OpenAI Codex CLI review (read-only)
codex review --base origin/main -c 'model_reasoning_effort="high"'

# Example B: Antigravity CLI non-interactive review (ALWAYS pass </dev/null on non-piped calls)
{ cat <<'PROMPT'
You are a code reviewer. Review ONLY the diff below. Output findings as:
FINDING: SEVERITY (P1|P2|P3) | CATEGORY | FILE:LINE | TITLE | ISSUE | FIX
If there are no issues, output: NO_FINDINGS

DIFF:
PROMPT
  git diff "$(git merge-base origin/main HEAD)"; } > /tmp/review-prompt.txt
agy -p "$(cat /tmp/review-prompt.txt)" </dev/null
```

- **Sensitive data guard:** Before sending diffs to external APIs, inspect for secrets, internal hostnames, or customer PII and redact/exclude external endpoints if needed.
- **Fallback:** If no cross-family CLI is available or quota-ready, label the top of the report as `Single-family review (NOT cross-family)` rather than faking consensus.
- **Oversized diffs:** Split changed files into logical path slices covering 100% of changed files instead of truncating blindly.

### Step 3: Collect, Stress-Test & Filter Protected Artifacts

- Stress-test non-trivial changes across Developer, Operations, End User, Security, and Business perspectives ([references/review-lenses.md](references/review-lenses.md)).
- **Protected Artifacts Filter:** Automatically discard any reviewer suggestion to delete durable docs under `docs/plans/`, `docs/solutions/`, `docs/decisions/`, `docs/sessions/`, or `docs/sprints/`.

### Step 4: Deduplicate, Triage & Report

- Normalize findings (`Source`, `Severity`, `Category`, `File:line`, `Title`).
- Deduplicate overlapping findings (`[Claude + Codex]`); mark single-model catches `[SOLO: ModelName]` in the Disagreements table. Judge solo findings on concrete `file:line` evidence — **never blindly auto-demote a cross-family solo catch**, and never downgrade `P1` security.
- **Triage:** **P1** Critical (blocks merge until resolved & re-reviewed) | **P2** Important (fix before merge if practical) | **P3** Nice-to-have (optional).
- Format the final report using [references/review-lenses.md](references/review-lenses.md#code-review-report-template).

## Cross-Harness Notes

- **Claude Code:** Runs 2–5 parallel `Agent` lenses inside `context: fork` alongside a background cross-family CLI review (`codex` or `agy`).
- **Codex:** Lacks Claude `Agent` fan-out; evaluate all 5 lenses from `references/review-lenses.md` in one structured pass over the full changed files, then invoke `agy -p "..." </dev/null` or Claude as the external reviewer.
- **Antigravity (`agy`):** Evaluate all 5 lenses directly or via `research` subagent, and invoke `codex review` as the cross-family pass.

## Gotchas

- **Headless `agy` stdin deadlock:** Always pass `</dev/null` to non-piped `agy -p "..."` invocations; headless `agy` denies shell tools and prints empty if asked to run git commands itself, so pass the diff text in the prompt.
- **Never skip full-file reads:** Diff hunks alone hide missing auth checks or caller mismatches earlier in the file.
- **P1 fix invalidates prior sign-off:** Any commit pushed after a P1 fix requires a fresh review pass on the new `HEAD` SHA.
