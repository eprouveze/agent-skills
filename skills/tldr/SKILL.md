---
name: tldr
description: "Recap what happened since the user last spoke in three crisp sections (TL;DR, Needs you, Open here / close?). Use on '/tldr', 'catch me up', or when asked what changed since you last spoke."
allowed-tools: Bash, Read, Glob, Grep
user-invocable: true
effort: low
metadata:
  version: "1.1.0"
  author: Emmanuel Prouveze
  argument-hint: "[optional scope, e.g. 'PR #142' or 'just auth']"
  tags: [session, recap]
---

# /tldr — Recap Since the User Last Spoke

Recap what happened since the user's last actual message, in a form they can act on without scrolling.

**When to use:** When invoked via `/tldr`, when catching up after background wakes, subagent runs, or scheduled checks, or when a concise status recap is requested mid-session.
**When NOT to use:** For a persistent-memory session-start briefing (use `/brief`) or closing and archiving a session (use `/learn` / session closeout).

## 1. Scope

Cover everything since the user's last actual message — not since session start, and not just the final tool call. Background wakes, scheduled runs, and PR/subagent events all count as unseen work.

If an argument names a narrower scope (a PR, a subsystem, "just the API side"), cover only that scope.

## 2. Verify Before Writing

Before producing the recap, inspect live git and PR state with the bundled deterministic preflight script rather than relying on memory:

```bash
python3 scripts/tldr-preflight.py --json
```

Check any running background tasks or subagents using your runtime's task-list tool as well.

## 3. Output Format

Output **exactly three sections** — nothing before them, nothing after:

**TL;DR** — 2 to 4 bullets. What changed and what is now true, as outcomes rather than tool-call narration. State plainly anything you could not verify. Put decision-driving metrics in a short table or on their own line.

**Needs you** — every open item requiring user input or action, one line each: the decision or action and what it unblocks, ordered by urgency. Write `Nothing` when nothing is blocked.

**Open here / close?** — what remains unfinished in THIS session: uncommitted or unpushed changes, open PRs, active background jobs, promised follow-ups (`None` if clean). Verify via `scripts/tldr-preflight.py` or read-only `git`/`gh` checks. End with one verdict line: `Safe to close` or `Keep open: <why>`.

### Example

```markdown
**TL;DR**
- Merged `org/repo#142` (`36e8e1ae`) once CI passed; `main` tests are green (`48/48`).
- Staging runner flagged 2 failed integration jobs on `feat/webhooks`; left branch untouched for inspection.

**Needs you**
- Rotate expired webhook signing secret in staging — unblocks `org/repo#149` and `#151`.

**Open here / close?**
- Background test watcher `task-4429` is still active.
Keep open: background CI watcher is anchored to this session.
```

## 4. Rules

- No new work inside `/tldr`. If something needs doing, list it under **Needs you**.
- Do not re-explain reasoning already visible above in the conversation.
- Do not repeat items already recapped in an earlier `/tldr` unless their state changed.
- Facts only, including failures, skipped checks, and unverified assumptions.
- No closing offer ("let me know if..."). Stop when the content stops.

## Cross-Harness Notes

- **Claude Code / Codex:** Run `python3 scripts/tldr-preflight.py --json` via shell, inspect task status, and print the 3-section recap directly.
- **Antigravity (`agy`):** Check `manage_task` (`list`) + `manage_subagents` (`list`) alongside `scripts/tldr-preflight.py --json`. When piping through `agy -p`, pass `</dev/null` on non-piped invocations.

## Gotchas

- **Verify live state first:** Always run `scripts/tldr-preflight.py` (or live `git status` / `gh pr list`) in the current turn so branch, SHA, dirty files, and PR states are directly observed.
- **Strict 3-section ceiling:** Do not add preambles, tool logs, or conversational sign-offs outside `TL;DR`, `Needs you`, and `Open here / close?`.
