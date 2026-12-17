---
name: council
description: "5-model strategic advisory with role-locked seats (Theorist, Validator, Provocateur, Diagnostician, Field Engineer) and synthesis. Use on 'council', 'ask the council', 'multi-model opinion', or '--collab'/'--hats'."
allowed-tools: Bash, Read, Write, Agent, Glob
user-invocable: true
effort: high
metadata:
  author: Emmanuel Prouveze
  version: "0.2.0"
  last-updated: "2026-12-17"
  last-consolidated: "2026-06-04"
  filePattern: "docs/council-sessions/**"
---

# Council — Multi-Model Strategic Advisory

Ask five role-locked LLM seats the same question in parallel, save raw seat outputs (`theorist.md` .. `field-engineer.md`), and synthesize consensus, disagreements, and a recommendation. The orchestrator performs the synthesis pass (never self-querying as a seat).

Full env overrides, CLI/API dispatch details, `--collab`, `follow-up`, and `--hats` specs live in [references/seats-and-modes.md](references/seats-and-modes.md).

## The Five Seats

| Seat | Default Model / Env | Role |
|---|---|---|
| **Theorist** | Gemini (`COUNCIL_THEORIST_MODEL`, via `agy`) | Research-grounded, framework-driven, lateral alternatives |
| **Validator** | OpenAI (`COUNCIL_VALIDATOR_MODEL`, `xhigh` via `codex`) | Eval methodology, defensible cases, instruction-following |
| **Provocateur** | Moonshot Kimi (`COUNCIL_PROVOCATEUR_MODEL`, thinking OFF) | Challenges premises, surfaces uncomfortable truths |
| **Diagnostician** | OpenAI (`COUNCIL_DIAGNOSTICIAN_MODEL`, `xhigh` via `codex`) | Names mechanism, cites stratified evidence, commits to action |
| **Field Engineer** | DeepSeek (`COUNCIL_ENGINEER_MODEL`, thinking ON) | Ready-to-paste artifacts, tabular root-cause analysis |

Optional extra seats (`xAI Grok`, `MiniMax`, `z.ai GLM`) and model overrides are documented in [references/seats-and-modes.md](references/seats-and-modes.md).

## 1. Preparation Protocol (Mandatory Before Launching)

The brief IS the work. Assemble it before dispatching any seat:
1. Read the **full** primary material (article, PRD, or code) — never send summaries; seats form opinions from primary sources.
2. Pull hard numbers (metrics, benchmarks, logs). No data = not ready.
3. Steel-man both sides before writing the brief so seats aren't anchored.
4. Write `docs/council-sessions/YYYY-MM-DD-<slug>/question.md` (`<slug>` = first 5 words, lowercase hyphenated, max 50 chars) containing: decision required, why now, full primary source material, performance data, case for, case against, alternatives, constraints, and numbered decision-shaped questions.

## 2. Execution

1. Check available CLIs/keys (`codex`, `agy`, `$KIMI_API_KEY`, `$DEEPSEEK_API_KEY`) and **scrub secrets/PII** before sending context to external APIs.
2. Copy `question.md` to a temp payload file (or use `jq --rawfile` / Python `json.dump` — never interpolate multi-line briefs in shell strings) so payloads exist on disk before launching background jobs.
3. Launch all available seats in parallel (subagents in Claude Code, or backgrounded CLI/curl jobs in Codex/Antigravity). When calling `agy`, always redirect stdin (`agy -p "<prompt>" </dev/null`) so it never hangs on TTY input, and ensure standalone `~/.local/bin/agy` wins over desktop app casks on PATH.
4. Verify every output file (`theorist.md`, `validator.md`, `provocateur.md`, `diagnostician.md`, `field-engineer.md`) exists and has real content (`>200` chars). Retry any failed/empty seat once; never count skipped or empty seats toward consensus.

## 3. Synthesis & Output

Write `docs/council-sessions/YYYY-MM-DD-<slug>/synthesis.md` in this exact order before presenting in chat, then delete temp files:
1. `# Council Synthesis — <date>` + `## Question`
2. `## Seats: <N> of <M> answered` + `## Seat positions` (one verifiable line per answering seat — required before claiming unanimity)
3. `## Consensus (agreed by majority)` with exact seat counts (`(<k> of <N>: ...)`)
4. `## Disagreements` table across seats + `## Recommendation`
5. `## Seats that did not answer` (with reason) + `## Seat summaries` one-liners

## Modes (see [references/seats-and-modes.md](references/seats-and-modes.md))

- `--collab <question>`: Two-round adversarial debate (`r1/` and `r2/` subdirs + shift matrix + anchoring watch).
- `follow-up <seat> <question>`: Replay shared context (`question.md` + seat answer + peer summaries) or resume a saved CLI session.
- `--hats <question>`: Six Thinking Hats single-round mode (five distinct role prompts + Blue Hat orchestrator synthesis).

## When to Use / Skip

- **Use:** Strategic bets, architecture/pricing/positioning tradeoffs, irreversible choices, tiebreakers, stress-testing blind spots.
- **Skip:** Simple factual lookups, tactical tasks with one clear right answer, routine code edits (`/codex-write` or `/pair-session`), or single-model reviews (`/second-opinion`).

## Gotchas

- **Kimi thinking ON hurts Provocateur quality:** keep reasoning trace OFF by default for Provocateur.
- **Never claim "Unanimous"** unless every answering seat in `## Seat positions` agrees on every sub-question.
- **Empty or `<200`-char responses:** treat as non-answers and retry before synthesizing; note missing seats explicitly.
- **API rate limits:** Moonshot and DeepSeek can throttle parallel bursts from one IP; retry failed calls sequentially.
