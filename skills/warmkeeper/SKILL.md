---
name: warmkeeper
description: "Session cache keep-alive: estimates a budget, then schedules 270s wakeups during brief idle pauses. Use on '/warmkeeper' when stepping away briefly mid-session."
allowed-tools: Bash, ScheduleWakeup
user-invocable: true
metadata:
  version: "1.0.0"
  author: Emmanuel Prouveze
---

# /warmkeeper — Intelligent Session Cache Keep-Alive

Keeps the prompt cache warm during brief idle pauses. The budget decision happens ONCE (while already in-context); subsequent pings are pure scheduled wakeups that never re-run the decision.

**Scope:** Interactive sessions only. Never invoke from unattended cron or daemon loops.

## Step 1: Parse Args

Inspect the raw invocation for `counter=N`:

| Input | Action |
|---|---|
| `/warmkeeper` (no counter) | First invocation -> go to **Budget decision** |
| `/warmkeeper counter=0` | Budget exhausted -> **Stop** |
| `/warmkeeper counter=N` (N > 0) | Dumb ping -> **Ping & reschedule** |
| `/warmkeeper stop` | User-requested stop -> **Stop** |

## Step 2A: Budget Decision (First Invocation Only)

Estimate an integer budget (0–5) from these signals in one pass, with no extra research:

| Signal | Effect |
|---|---|
| Last message: "brb", "one sec", "let me check", "give me a moment", "stepping away" | `budget = 3` |
| Last message: "meeting", "on a call", "lunch", "back in X min/h" | `budget = 4` |
| Last message: "bye", "done", "thanks", "signing off", "closing", "goodnight" | `budget = 0` (stop immediately) |
| Pending question to the user (last assistant turn ends with `?`) | `+1` |
| Local daytime 09:00–18:00 (active hours) | `+1` |
| Local night 22:00–07:00 | `-1` (min 0) |
| No clear signal | `budget = 2` |

Cap at `5`. Any goodbye signal forces `budget = 0`.

**Shallow-session rule:** If this is a short/fresh session with few turns and little built-up context, set `budget = 0` — the prompt cache TTL is 5 minutes, and a shallow context gains nothing from warming.

Print one line: `warmkeeper: budget=N (reason: <brief rationale>)`

If `budget = 0`: log and **stop** — no scheduling.

## Step 2B: Dumb Ping (`counter=N > 0`)

No judgment. Just:
1. Note: `warmkeeper: ping (counter remaining after this = N-1)`
2. Proceed to log + schedule.

## Step 3: Log

Append one JSON line to `.claude/warmkeeper-pings.jsonl` (create `.claude/` if needed; keep gitignored):

```json
{"ts": "<ISO8601>", "type": "decision|ping|stop", "budget_remaining": 3, "note": "<brief>"}
```

- `type`: `"decision"` on first call, `"ping"` on subsequent calls, `"stop"` when ending.
- `budget_remaining`: value after this event (`0` on the final ping before stop).

Do **not** commit `.claude/warmkeeper-pings.jsonl` — it is ephemeral session state.

## Step 4: Schedule or Stop

**If `budget_remaining > 0`:**
Schedule a wakeup in **270 seconds** (stays inside the 5-minute prompt cache TTL):
- `delaySeconds`: `270`
- `reason`: `warmkeeper: session cache keep-alive (budget_remaining pings left)`
- `prompt`: `/warmkeeper counter=<budget_remaining>`

Counter semantics: `counter=N` means `N` pings still to fire including this one. On decision with `budget=N`, schedule `/warmkeeper counter=N`. On each ping with `counter=N`, decrement and schedule `/warmkeeper counter=N-1`. At `counter=0`, stop.

**If `budget_remaining = 0`:**
Print: `warmkeeper: budget exhausted — session warmed for <budget * 270 / 60> min` and stop.

## Stop Path

When stopping (`counter=0`, `/warmkeeper stop`, or `budget=0`):
1. Append a `"stop"` log entry.
2. Print: `warmkeeper: stopped (N pings fired, cache warm for ~Xmin)`
3. Schedule nothing further.

## Cross-Harness Notes

- **Claude Code:** Uses `ScheduleWakeup` (`delaySeconds: 270`).
- **Antigravity:** Maps to `schedule` (`DurationSeconds: 270`, `Prompt: "/warmkeeper counter=..."`). Note: if running `agy` headless (`agy -p "..." </dev/null`), do not schedule wakeups.
- **Codex:** Interactive terminal runs without a wakeup scheduler cannot self-retrigger — log `budget=0` and stop rather than sleeping in a shell.

## Gotchas

- Never replace the scheduler with a shell `sleep` loop — `sleep` blocks the terminal and wastes process slots.
- Never commit `.claude/warmkeeper-pings.jsonl` to git.
- Apply the shallow-session rule honestly; warming a 2-turn conversation wastes quota.
