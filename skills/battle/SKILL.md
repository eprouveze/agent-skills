---
name: battle
description: "Benchmark AI model combos (Claude, agy, Codex, Kimi, DeepSeek) on the same coding task and score tokens, cost, speed, and quality. Use when asked to 'battle', 'benchmark models', 'compare models', or 'which model is best'."
allowed-tools: Bash, Read, Edit, Write, Glob, Grep, Agent, TodoWrite
user-invocable: true
effort: high
metadata:
  author: Emmanuel Prouveze
  version: "1.1.0"
  last-updated: "2026-12-17"
  last-consolidated: "2026-06-04"
---

# /battle — Multi-Model Coding Benchmark

Run the same self-contained, measurable coding task across AI model combinations in isolated git worktrees and score each on **time**, **tokens**, **cost**, and **quality**.

Detailed judging rubrics, full report templates, history/cleanup steps, and the standing Gold Chassis longitudinal benchmark live in [references/scoring-and-templates.md](references/scoring-and-templates.md).

## Contestants & Modes

- **Solo:** `C` (Claude), `G` (Gemini via `agy` or legacy `gemini`), `X` (Codex CLI), `K` (Kimi via `KIMI_API_KEY`), `D` (DeepSeek via `DEEPSEEK_API_KEY`).
- **Delegation combos:** `CG` (Claude+Gemini), `CX` (Claude+Codex), `GX` (Gemini+Codex), `CGX` (All Three).
- **Pair-session (`--full` only, `/pair-session`):** `PS-CX`/`PS-CG` (standard), `PP-CX`/`PP-CG` (ping-pong TDD), `SS-CX`/`SS-CG` (strong-style).

| Mode | Flag | Contestants |
|---|---|---|
| **Quick** | `--quick` / `-q` | `C, G, X` |
| **Standard** | *(default)* | `C, G, X, CG, CX, GX, CGX` |
| **Full** | `--full` / `-f` | All 13 (adds pair-session combos sequentially) |

## Execution Flow

### Step 0–1: Pre-Flight & Worktree Isolation
Extract the self-contained task (ask if missing). Warn if `git status --porcelain` is dirty — worktrees fork from `HEAD`.

```bash
BATTLE_ID=$(date +%Y%m%d-%H%M%S)
BATTLE_DIR=".claude/battles/$BATTLE_ID"
CURRENT_SHA=$(git rev-parse HEAD)
mkdir -p "$BATTLE_DIR"
command -v agy >/dev/null 2>&1 && GEMINI_AVAILABLE=true || GEMINI_AVAILABLE=false
codex --help >/dev/null 2>&1 && CODEX_AVAILABLE=true || CODEX_AVAILABLE=false
for CONTESTANT in claude gemini codex claude-gemini claude-codex gemini-codex all-three; do
  git branch "battle/${BATTLE_ID}/${CONTESTANT}" "$CURRENT_SHA"
  git worktree add "$BATTLE_DIR/$CONTESTANT" "battle/${BATTLE_ID}/${CONTESTANT}" --quiet
done
```

If neither `agy` nor `codex` (nor API keys) is present, inform the user (`agy` and/or `codex` needed to battle).

### Admission Probe (Mandatory Before Scoring)
Run one trivial completion check per lane first. A lane that fails or returns empty during admission is **`not-provisioned`** and excluded from the leaderboard — never scored `DNF` or `0` (those require passing admission first).

### Step 2: Identical Model-Agnostic Prompt
Send every contestant the exact same prompt:
```text
## Task
[USER'S TASK DESCRIPTION]

## Requirements
- Make all necessary edits directly in this repository (files, tests, conventions per project docs)
- Commit your work when done (single commit with descriptive message)

## Working Directory
You are in an isolated copy of the repository. Edit freely — this is your workspace.
```

### Step 3: Run Contestants (Parallel Independent Lanes)
Use portable millisecond timing (`python3 -c 'import time; print(int(time.time()*1000))'`) — never GNU-only `date +%s%N` (broken on macOS BSD `date`).

- **Claude (`C`):** Run an isolated agent in `$BATTLE_DIR/claude` AFTER generating the prompt (no warm-up advantage) and commit `git add -A && git commit -m "battle: claude solo — [TASK]"`.
- **Gemini (`G`):** Always redirect stdin (`</dev/null`) so `agy` never deadlocks on TTY input:
  ```bash
  START_G=$(python3 -c 'import time; print(int(time.time()*1000))')
  (cd "$BATTLE_DIR/gemini" && agy -p "$BATTLE_PROMPT" </dev/null 2>"$BATTLE_DIR/gemini-stderr.txt")
  END_G=$(python3 -c 'import time; print(int(time.time()*1000))')
  echo $((END_G - START_G)) > "$BATTLE_DIR/gemini-time_ms.txt"
  git -C "$BATTLE_DIR/gemini" add -A && git -C "$BATTLE_DIR/gemini" commit -m "battle: gemini solo — [TASK]" --allow-empty
  ```
- **Codex (`X`):** Pass `--add-dir "$(git rev-parse --git-common-dir)"` so `workspace-write` can write into the worktree's gitdir:
  ```bash
  START_X=$(python3 -c 'import time; print(int(time.time()*1000))')
  codex exec -s workspace-write --add-dir "$(git rev-parse --git-common-dir)" -c approval_policy=never \
    --model "${BATTLE_CODEX_MODEL:-gpt-5.5}" -c model_reasoning_effort=xhigh -C "$BATTLE_DIR/codex" - <<<"$BATTLE_PROMPT" \
    2>"$BATTLE_DIR/codex-stderr.txt"
  END_X=$(python3 -c 'import time; print(int(time.time()*1000))')
  echo $((END_X - START_X)) > "$BATTLE_DIR/codex-time_ms.txt"
  git -C "$BATTLE_DIR/codex" add -A && git -C "$BATTLE_DIR/codex" commit -m "battle: codex solo — [TASK]" --allow-empty
  ```
- **Kimi (`K`) / DeepSeek (`D`) / Combos:** Invoke via env-var API keys (`KIMI_API_KEY`, `DEEPSEEK_API_KEY`) or run architect -> implement -> review sequentially inside the pair worktree and commit.

### Step 4: Measure Metrics (Diffs & Time)
```bash
CURRENT_SHA=$(git rev-parse HEAD)
for CONTESTANT in claude gemini codex claude-gemini claude-codex gemini-codex all-three; do
  DIR="$BATTLE_DIR/$CONTESTANT"
  if [ -d "$DIR/.git" ] || [ -f "$DIR/.git" ]; then
    TIME=$(cat "$BATTLE_DIR/${CONTESTANT}-time_ms.txt" 2>/dev/null || echo "N/A")
    FILES_CHANGED=$(git -C "$DIR" diff "$CURRENT_SHA" --name-only 2>/dev/null | wc -l | tr -d ' ')
    LINES_ADDED=$(git -C "$DIR" diff "$CURRENT_SHA" --numstat 2>/dev/null | awk '{s+=$1} END {print s+0}')
    LINES_REMOVED=$(git -C "$DIR" diff "$CURRENT_SHA" --numstat 2>/dev/null | awk '{s+=$2} END {print s+0}')
    printf "time_ms=%s\nfiles_changed=%s\nlines_added=%s\nlines_removed=%s\n" \
      "$TIME" "$FILES_CHANGED" "$LINES_ADDED" "$LINES_REMOVED" > "$BATTLE_DIR/${CONTESTANT}-metrics.txt"
    git -C "$DIR" diff "$CURRENT_SHA" > "$BATTLE_DIR/${CONTESTANT}-diff.patch"
    git -C "$DIR" diff "$CURRENT_SHA" --name-only > "$BATTLE_DIR/${CONTESTANT}-files.txt"
  fi
done
```

### Step 5: Blind Judging, Cost & Report
- **Never let a model judge its own named output.** Scrub model names (`Output A`, `Output B`), randomize pair orders (both A/B and B/A for cross-family judges), and let passing machine tests outrank LLM judge preferences.
- Compute **CPCS** (`Total cost / (Quality% / 100)`) and **Efficiency Score**, print the leaderboard, log to `.claude/battle-history.jsonl`, and ask before merging or cleaning up worktrees — see [references/scoring-and-templates.md](references/scoring-and-templates.md).

## Fairness Rules & Gotchas

- **Identical prompts & no warm-up** for the orchestrator solo lane; **disclose tool/memory differences** per lane.
- **macOS `date` `%N` bug:** BSD `date` prints literal `N`; use `python3` millisecond timing.
- **`LINES_REMOVED` `awk` column:** `git diff --numstat` prints `added<TAB>removed<TAB>path`; sum `$2` for removed lines.
- **Codex worktree permissions & flags:** Use `-c approval_policy=never -c model_reasoning_effort=xhigh --add-dir "$(git rev-parse --git-common-dir)"` instead of deprecated `--full-auto`.
- **Headless `agy`:** Always pass `</dev/null` on `agy -p` calls.
- **Time is a tie-breaker only:** `< 2x` wall-time difference is a tie; `DNF` means crash/non-termination, never "slower than an arbitrary cap".
