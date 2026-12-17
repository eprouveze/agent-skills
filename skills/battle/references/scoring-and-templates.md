# /battle — Scoring Rubrics, Report Template & Longitudinal Chassis

## Detailed Quality Scoring

### Anonymized Judging & Cross-Validation
1. Strip model names — label outputs `Output A`, `Output B`, `Output C`, etc.
2. Randomize order per pair (both `A/B` and `B/A` orders when running cross-family judges; count a vote only when self-consistent across both orders, and exclude empty judge outputs).
3. Same judge = consistent rubric across all contestants. Disclose: *"All outputs scored anonymized; machine test gates outrank LLM preferences."*
4. Automated unit/integration tests and hidden fixtures always outrank subjective LLM judge opinions.

### Pairwise Comparison (Preferred — ~85% Human Alignment)
```text
Compare Output A vs Output B for the task: [TASK]

Which output is better? Consider:
1. Correctness — does it work? Logic errors? Edge cases?
2. Completeness — all requirements met?
3. Code quality — clean, idiomatic, readable?
4. Error handling — graceful failures? Validation?
5. Performance — efficient? No obvious bottlenecks?
6. Security — no injection vectors? Safe defaults?

Respond with:
WINNER: A or B or TIE
CONFIDENCE: high/medium/low
REASONING: <1-2 sentences per dimension>
```
Run all pairwise matchups and convert to Elo-style ranking.

### Point-Wise Scoring (Fallback / Supplement)
Score 7 dimensions (1–10) with a non-generating judge on anonymized output:

| Dimension | What to Evaluate |
|---|---|
| **Correctness** | Does the code work? Logic errors? Edge cases handled? |
| **Completeness** | Does it fulfill all requirements? Missing pieces? |
| **Code Quality** | Clean, readable, idiomatic? Good naming? |
| **Error Handling** | Graceful failures? Input validation? |
| **Performance** | Efficient algorithms? No obvious bottlenecks? |
| **Security** | No injection vectors? Safe defaults? |
| **First-Attempt Pass** | Worked without iteration? (binary: `10` or `0`) |

- Deduct: syntax errors (`-3`), missing requirements (`-2` each), poor naming (`-1`), no error handling (`-2`).
- Bonus: elegant solution (`+1`), beyond-requirements quality (`+1`).

### Echo Chamber Detection
Flag models with >90% identical output:
```text
ECHO CHAMBER WARNING: Contestants [X] and [Y] produced >90% similar output.
Scores may be inflated. Consider running with a different task.
```

### Requirements Coverage (`/evaluate-plan`)
1. Use the battle task description as the source spec (Phase 1).
2. Extract discrete requirements into a checklist (Phase 2).
3. Grade each contestant: Covered (`1.0`), Partial (`0.5`), Missing (`0`), Misinterpreted (`0`).
4. **Coverage Score** = `(Covered + 0.5 * Partial) / Total * 100`.

### Statistical Validity
- Run each configuration **3+ times** when publishing verdicts; report **mean and variance** (not best score).
- Differences `< 3` percentage points are noise.
- Document token budgets, reasoning effort, and tool/sandbox parity per lane.

---

## Full Battle Report Template

```markdown
## Battle Report — [TASK DESCRIPTION]

**Battle ID:** [BATTLE_ID]
**Date:** [DATE]
**Models Available:** Claude + Gemini + Codex (or subset)

### Leaderboard

| Rank | Contestant | Quality | Time | Est. Cost | Efficiency Score |
|---|---|---|---|---|---|
| 1 | [BEST] | 85% | 12s | $0.02 | 94 |

**Primary metric: Cost-Per-Correct-Solution (CPCS)** = `Total cost / (Quality% / 100)` (lower is better).
**Efficiency Score** = `(Quality% * 0.5) + (Speed_normalized * 0.15) + (Cost_normalized * 0.15) + (First_attempt_pass * 0.2)`.

### Detailed Scores & Head-to-Head Comparison

| Dimension | Claude | Gemini | Codex | C+G | C+X | CGX |
|---|---|---|---|---|---|---|
| Correctness / Completeness / Quality / Errors / Perf / Security | ... | ... | ... | ... | ... | ... |

### Key Insights & Recommendation
1. **Best overall / Best quality-cost ratio / Fastest / Cheapest acceptable / Diminishing returns**
- **Best single model** / **Best pair** / **Skip**

### Raw Data
Battle directory: `$BATTLE_DIR`
```

---

## History, Strategy & Cleanup (Steps 8–11)

- **Step 8 (Save history):** Append JSON line `{id, date, task, winner, scores, recommendation}` to `.claude/battle-history.jsonl`.
- **Step 9 (Aggregate strategy, optional):** After 3+ battles, summarize recommended combos by task type (`Boilerplate`, `Complex Logic`, `Refactoring`, `Tests`).
- **Step 10 (Apply winner, optional):** Ask the user before merging `battle/$BATTLE_ID/<winner>` (`git merge "$WINNER_BRANCH" --no-edit`).
- **Step 11 (Cleanup):** Ask before removing worktrees (`"Clean up battle worktrees? (Y/n) — diffs and metrics are preserved either way."`):
  ```bash
  for CONTESTANT in claude gemini codex claude-gemini claude-codex gemini-codex all-three; do
    git worktree remove "$BATTLE_DIR/$CONTESTANT" --force 2>/dev/null
    [ "$CONTESTANT" != "$WINNER" ] && git branch -D "battle/$BATTLE_ID/$CONTESTANT" 2>/dev/null
  done
  ```
  (Preserve `.patch` diffs, metrics, and transcripts in `$BATTLE_DIR`.)

---

## Standing Longitudinal Gold Chassis (Regression Check)

Ad-hoc `/battle` prompts compare within one run; use a frozen baseline prompt across model upgrades to detect silent coding regressions:

> Write a Python function `parse_duration(s: str) -> float` that parses a duration string like `"1h30m"`, `"90m"`, `"45s"`, or `"2h"` into total seconds. Support any combination of `h`/`m`/`s` components in that order, each optional, with no separators. Raise `ValueError` on malformed input. Include at least 5 unit tests covering the combinations above plus malformed inputs.

Run solo on newly added/upgraded models and verify all 5+ assertions pass (`passed = True` iff valid combinations return exact floats and malformed inputs raise `ValueError`).

---

## Cost Notes, Anti-Patterns & Error Handling

### Anti-Patterns
- **Biased judging:** Acknowledge bias if scoring own-family output; prefer cross-family blind judging + automated tests.
- **Skipping slow models:** Slow runs are data points, never a reason to skip.
- **Over-optimizing prompts for one model:** Keep prompts model-agnostic and identical across lanes.
- **Comparing apples to oranges / trivial tasks:** Keep scope identical and tasks non-trivial enough to differentiate models.
- **Ignoring cost:** A 2% quality gain at 10x cost loses on CPCS.

### Error Handling

| Error | Action |
|---|---|
| `agy` or `codex` CLI unavailable | Skip affected combos; note in report |
| Admission probe errors/empty | Record `not-provisioned`; exclude from leaderboard (never `DNF` or `0`) |
| Crash / non-termination post-probe | Record `DNF`, score `0` |
| Empty diff | Score `0` across dimensions; note in report |
| Syntax errors in output | Do not fix; deduct correctness |
| Worktree creation / cleanup fail | Fallback `git stash` + branch checkout / `git worktree prune` |
