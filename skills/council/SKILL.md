---
name: council
description: "Ask up to 5 AI models from different companies the same question, each in a fixed role, and write one synthesis. Works with fewer models too. Use on 'council', 'ask the council', 'multi-model opinion', or '--collab'/'--hats'."
allowed-tools: Bash, Read, Write, Agent, Glob
user-invocable: true
effort: high
metadata:
  author: Emmanuel Prouveze
  version: "0.4.0"
  last-updated: "2026-12-29"
  last-consolidated: "2026-06-04"
  filePattern: "docs/council-sessions/**"
---

# Council — Multi-Model Strategic Advisory

Ask several AI models from different companies the same question at once, each in its own role, save every raw answer, then write one synthesis. The agent that runs the council writes the synthesis and is never a seat. The person decides.

`scripts/council.py` does the asking (Python 3.9+, nothing to install). Modes and variables: [references/seats-and-modes.md](references/seats-and-modes.md).

## What you need, and with fewer models

```bash
python3 scripts/council.py check      # which seats can answer on this machine, and what is missing
```

| Seat | Runs through | You need | Role |
|---|---|---|---|
| **Theorist** | `agy` | Antigravity CLI, signed in | Frameworks, evidence, lateral alternatives |
| **Validator** | `codex` | Codex CLI, signed in | Can the claim be tested? What would prove it wrong? |
| **Diagnostician** | `codex` | same | Names the mechanism, commits to an action |
| **Provocateur** | Kimi API | `KIMI_API_KEY`, paid per use | Challenges the premise |
| **Engineer** | DeepSeek API | `DEEPSEEK_API_KEY`, paid per use | Concrete steps, what breaks first |

You do not need all of them. The script uses what it finds and names the result honestly:

| Other companies that answered | The script calls it |
|---|---|
| 2 or more | council |
| 1 | second opinion |
| 0 (3 isolated sessions of your own provider: audience, sceptic, builder; or 5 hats with `--hats`) | same-model review: it shares the same blind spots |

Never present the last two as a council.

## Single-Subscription Mode

Works out of the box with only Claude, only ChatGPT/Codex, or only Gemini/Antigravity, and upgrades automatically to a second opinion or full council when a second provider is added later.

- **Path A (CLI installed: `claude`, `codex`, or `agy`):** `council.py run` runs 3 isolated fresh sessions (`audience`, `sceptic`, `builder`), or 5 isolated hat lenses (`white`, `red`, `black`, `yellow`, `green`) with `--hats`, each in its own empty temporary folder, and labels `seat-status.json` as `"kind": "same-model review"`. Pass `--synthesiser openai` on Codex or `--synthesiser google` on Antigravity.
- **Path B (No CLI binary on `PATH`, e.g. Claude Desktop / Cowork):** When `council.py check` reports no CLI binary is ready, launch 3 parallel isolated subagents via `Agent` (`Audience`, `Sceptic`, `Builder`, or the 5 hats `White`, `Red`, `Black`, `Yellow`, `Green` for `--hats`). Pass ONLY the `question.md` file and that role's lens prompt from [references/seats-and-modes.md](references/seats-and-modes.md) (never another lens's output). Save each reply to `<session-dir>/<role>.md`, write `<session-dir>/seat-status.json` with `"kind": "same-model review"`, and synthesize honestly without ever claiming a multi-model council.

## 1. Preparation Protocol (Mandatory Before Launching)

The brief IS the work. Assemble it before dispatching any seat:
1. Read the **full** primary material (article, PRD, or code) — never send summaries; seats form opinions from primary sources.
2. Pull hard numbers (metrics, benchmarks, logs). No data = not ready.
3. Steel-man both sides before writing the brief so seats aren't anchored.
4. Write `docs/council-sessions/YYYY-MM-DD-<slug>/question.md` (`<slug>` = first 5 words, lowercase hyphenated, max 50 chars) containing: decision required, why now, full primary source material, performance data, case for, case against, alternatives, constraints, and numbered decision-shaped questions.

## 2. Execution

1. **The whole of `question.md` is sent to every company that `check` lists.** Remove secrets, names and private data first; if that is not possible, ask the person before sending.
2. Run it from this skill's folder:
   ```bash
   python3 scripts/council.py run <session-dir>/question.md --out <session-dir> [--hats]
   ```
   Seats run in parallel. One that fails, times out or answers with fewer than 200 characters is reported as no answer.
3. Read `<session-dir>/seat-status.json`: which seats answered, the model (for command-line seats, the one requested), the tokens of the API seats, and the label to use (council, second opinion or same-model review).
4. Retry a failed seat once: same command, same folder, plus `--seats <name>`. The status file is updated. Never count a missing seat towards consensus.

Cost: seats on a CLI use that plan's allowance; the two API seats are paid per token. Their tokens are in `seat-status.json`. If the agent writing the synthesis is not Claude, add `--synthesiser openai` (or `google`, `moonshot`, `deepseek`): its own seats are not asked as outside opinions, and when 0 outside families are ready it falls back cleanly to your own CLI (or Claude when available as an outside family).

## 3. Synthesis & Output

Write `docs/council-sessions/YYYY-MM-DD-<slug>/synthesis.md` in this exact order before presenting in chat:
1. `# Council Synthesis — <date>` (or `# Same-Model Review Synthesis` / `# Second Opinion Synthesis` matching `kind`) + `## Question`
2. `## Seats: <N> of <M> answered` + `## Seat positions` (one verifiable line per answering seat: multi-model `Theorist`, `Validator`, `Diagnostician`, `Provocateur`, `Engineer`; single-subscription `Audience`, `Sceptic`, `Builder`; or `--hats` `White`, `Red`, `Black`, `Yellow`, `Green`; required before claiming unanimity)
3. `## Consensus (agreed by majority)` with exact seat counts (`(<k> of <N>: ...)`)
4. `## Disagreements` table across the answering seats (multi-model, fallback, or hat columns) + `## Recommendation`
5. `## Seats that did not answer` (with reason) + `## Seat summaries` one-liners

## Modes (see [references/seats-and-modes.md](references/seats-and-modes.md))

- `--collab <question>`: Two-round adversarial debate (`r1/` and `r2/` subdirs + shift matrix + anchoring watch).
- `follow-up <seat> <question>`: Replay shared context (`question.md` + seat answer + peer summaries) or resume a saved CLI session.
- `--hats <question>`: Six Thinking Hats single-round mode via `council.py run --hats` (5 distinct role prompts across outside seats or 5 isolated single-provider sessions + Blue Hat orchestrator synthesis).

## When to Use / Skip

- **Use:** Strategic bets, architecture/pricing/positioning tradeoffs, irreversible choices, tiebreakers, stress-testing blind spots.
- **Skip:** Simple factual lookups, tactical tasks with one clear right answer, routine code edits (`/codex-write` or `/pair-session`), or single-model reviews (`/second-opinion`).

## Gotchas

- **Model names go stale.** The defaults were checked on 2026-12-25. If a seat fails with "model not found", set its variable (see the reference) and tell the person.
- **A seat that writes about something it did not see is guessing.** Seats read text only, never pictures or links. Check a claim before you act on it.
- **Never claim "Unanimous"** unless every answering seat in `## Seat positions` agrees on every sub-question.
- **Empty or `<200`-char responses:** treat as non-answers and retry before synthesizing; note missing seats explicitly.
- **`Prompt is too long` from a `claude -p` seat:** the machine's own plugins and servers filled the context. The script starts that seat with `--safe-mode` for this reason.
