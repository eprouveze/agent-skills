---
name: retro
description: "Mine completed PRs and session transcripts for coding standards, doc navigation gaps, and tool waste. Use on '/retro', 'mine this PR', 'retrospective', or after PR reviews to prevent repeat corrections."
allowed-tools: Bash, Read, Write, Edit, Glob, Grep
user-invocable: true
context: fork
effort: medium
metadata:
  version: "1.0.0"
  author: Emmanuel Prouveze
---

# /retro — Retrospective Mining for Standards & Navigation Gaps

Inspired by Matt Pocock's *Fixing the PR Bottleneck* (AI Hero, Oct 2026, #39):
mines completed PRs and session transcripts to ensure lessons and signposts feed back into the system.

Explicit design goal: **Never write the same human review comment twice.**

## Why This Skill Exists

When engineering agents work on PRs, friction occurs in three main areas:
1. **Navigation-pointer gaps:** Agents wander or explore the wrong directories because `CLAUDE.md` / `AGENTS.md` or pointer maps don't signpost key files.
2. **Tool economy waste:** Subagents make repetitive shell/read calls or enter high-error loops.
3. **Coding standards gaps:** Recurring reviewer corrections should be codified into automated review checks (`.claude/brand.json` or your `review` skill) rather than manually corrected each time.

## When to Use

- After a PR is completed or reviewed.
- During weekly retrospectives or post-mortems on stuck tasks.
- To check whether a newly touched subsystem needs signposting in `CLAUDE.md` / `AGENTS.md`.

## Protocol

### Step 1: Run the Retro Mining Script

Run `scripts/retro_mine.py` (bundled in this skill directory) against the PR, a local diff, or a session transcript:

```bash
# Against a specific PR (uses gh CLI)
python3 scripts/retro_mine.py --pr <PR_NUMBER>

# Against the local git diff vs origin/main
python3 scripts/retro_mine.py

# With a session transcript and/or custom pointer doc
python3 scripts/retro_mine.py --pointer AGENTS.md --transcript ~/.claude/projects/.../<session>.jsonl

# Emit JSON for downstream tooling
python3 scripts/retro_mine.py --json
```

### Step 2: Triage Findings

1. **Navigation-Pointer Gaps:**
   - Check if modified files belong to directories omitted from `CLAUDE.md` / `AGENTS.md`.
   - If missing, add concise signposts to `CLAUDE.md`, `AGENTS.md`, or relevant `docs/` index files (gotchas and signposts only).
2. **Tool Economy:**
   - If error rate exceeds 30% or `waste_flag` is true, inspect the failing tool calls in the transcript.
   - Update skill definitions or task prompts to prevent repetitive tool errors.
3. **Coding Standards Updates:**
   - For repo-specific standards (RLS policies, currency handling, client/server boundaries), add rules to `.claude/brand.json` under `review_checks` (if the repo uses one) so `/review` enforces them automatically.
   - For universal patterns, update your `review` skill or `CLAUDE.md` / `AGENTS.md`.

## Cross-Harness Notes

- **Claude Code:** Runs isolated via `context: fork` and inspects `~/.claude/projects/.../*.jsonl` transcripts read-only.
- **Codex:** Run `python3 scripts/retro_mine.py` directly on the PR or local branch diff (`--pointer AGENTS.md` if the repo uses `AGENTS.md`).
- **Antigravity (`agy`):** Run `scripts/retro_mine.py` via shell or analyze output in `agy -p "<prompt>" </dev/null` (always pass `</dev/null` on non-piped `agy` calls).

## Gotchas

- **`.claude/brand.json` is optional:** Not every repo ships `.claude/brand.json`; record repo-wide standards in your `review` skill, `CLAUDE.md`, or `AGENTS.md` instead of inventing an unused config file.
- **No `CLAUDE.md` bloat:** Keep additions to concise navigation signposts and gotchas — never paste multi-paragraph narratives or duplicate existing docs.
- **Transcript privacy & scope:** Inspect session JSONLs read-only; never commit raw transcripts or secrets into PRs.
- **PR diff accuracy:** Run `git fetch origin main` before executing `scripts/retro_mine.py` on a branch so the diff base isn't stale.
