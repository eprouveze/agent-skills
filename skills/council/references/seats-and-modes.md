# Council Reference: Seats, Invocation & Special Modes

Detailed reference split out from `SKILL.md` for progressive disclosure.

## Configuration

All optional. Defaults checked on 2026-12-25.

| Variable | Default | Used by |
|---|---|---|
| `COUNCIL_THEORIST_MODEL` | the Antigravity CLI's own default | theorist |
| `COUNCIL_VALIDATOR_MODEL` | `gpt-6.2-sol` | validator |
| `COUNCIL_DIAGNOSTICIAN_MODEL` | `gpt-6.2-sol` | diagnostician |
| `COUNCIL_PROVOCATEUR_MODEL` | `kimi-k3.1-pro`, reasoning effort `low` | provocateur |
| `COUNCIL_ENGINEER_MODEL` | `deepseek-flash` | engineer |
| `COUNCIL_CLAUDE_MODEL` | the Claude Code default | `audience`, `sceptic`, `builder`, and single-subscription `--hats` when `--synthesiser anthropic` (or as outside fallback) |
| `COUNCIL_CODEX_MODEL` | the Codex CLI default | `audience`, `sceptic`, `builder`, and single-subscription `--hats` when `--synthesiser openai` |
| `COUNCIL_AGY_MODEL` | the Antigravity CLI default | `audience`, `sceptic`, `builder`, and single-subscription `--hats` when `--synthesiser google` |

In this file `council.py` means `python3 scripts/council.py`, run from this skill's folder. Retry one seat at a time: two retries at once in the same folder can overwrite each other's status.

`council.py run` options: `--seats a,b` (only these), `--hats` (Six Thinking Hats: `white`, `red`, `black`, `yellow`, `green`), `--timeout 600` (seconds per seat), `--max-tokens 6000` (limit for the API seats), `--synthesiser` (which family writes the synthesis: its seats are not asked as outside opinions), `--raw` (send the file as it is, for custom prompts that bring their own role).

To add another OpenAI-compatible provider, add a row to `SEATS` and a role to `ROLES` in `scripts/council.py`.

### Single-Subscription Fallback Prompts (Path A CLI & Path B Subagents)

Used automatically by `council.py run` when 0 outside families are ready, or passed verbatim to parallel isolated `Agent` subagents when no CLI binary is on `PATH` (e.g., Claude Desktop / Cowork):
- **Audience (`audience`):** "You are someone who meets this for the first time. Say where you are confused, bored or moved, and why."
- **Sceptic (`sceptic`):** "You are a sceptical editor. Say what to cut, and the strongest argument against the whole idea."
- **Builder (`builder`):** "You are the person who has to make it. Say what is over-stuffed, what costs most and what you would do first."

For Path B, pass ONLY `question.md` plus one lens prompt above (never another lens's output), save `<session-dir>/<role>.md`, and write `<session-dir>/seat-status.json` with `"kind": "same-model review"`.

## Synthesis Template

Match the heading to `seat-status.json`'s `kind` (`Council Synthesis`, `Second Opinion Synthesis`, or `Same-Model Review Synthesis`). Replace the multi-model seat names below with `Audience`, `Sceptic`, `Builder` in single-subscription mode, or `White`, `Red`, `Black`, `Yellow`, `Green` in `--hats` mode.

```markdown
# Council Synthesis — <date>
# (or: # Same-Model Review Synthesis (<date>) / # Second Opinion Synthesis (<date>))

## Question
<one-sentence statement of the decision>

## Seats: <N> of <M> answered
## Seat positions
- Theorist / Audience / White: <one verifiable line>
- Validator / Sceptic / Red: <one verifiable line>
- Provocateur / Builder / Black: <one verifiable line>
- Diagnostician / Yellow: <one verifiable line>
- Engineer / Green: <one verifiable line>

## Consensus (agreed by majority)
- <point agreed by majority> (<k> of <N>: <seat names>)

## Disagreements
| Topic | Seat 1 | Seat 2 | Seat 3 | ... |
|---|---|---|---|---|
| ... | ... | ... | ... | ... |

## Recommendation
<the orchestrator's synthesis based on all answering seats + evidence>

## Seats that did not answer
- <seat>: <reason, or "None">
```

---

## `--collab` Mode (`/council --collab <question>`)

Two-round adversarial debate. Works identically in multi-model mode and single-subscription mode (`audience`, `sceptic`, `builder` debate across `r1/` and `r2/`).
1. **Round 1:** `council.py run $D/question.md --out $D/r1` (or in Path B without a CLI binary, launch 3 parallel isolated `Agent` subagents for `audience`, `sceptic`, `builder` and save `$D/r1/{audience,sceptic,builder}.md` plus `seat-status.json` with `"kind": "same-model review"`).
2. **Round 2:** Build `$D/r2-prompt.md` containing `question.md` + every Round 1 answer under `### <Seat> (Round 1)` headers, asking each seat:
   - Do you stand by your Round 1 position?
   - What did another seat see that you missed? (Name the seat.)
   - What do you disagree with, and why? (Name the seat.)
   - What is your revised recommendation?
   Then `council.py run $D/r2-prompt.md --out $D/r2` (without `--raw`, so that each seat keeps its role; in Path B, launch 3 fresh parallel `Agent` subagents with `$D/r2-prompt.md` and each role's lens prompt). A very long prompt (over about 120 KB) does not fit the theorist's command line on Linux: shorten the Round 1 answers.
3. **Synthesis:** Weight R2 more heavily than R1, label single-subscription runs as `same-model review` (noting higher anchoring risk when all roles share one model family), and include:
   - `## What shifted between rounds` table (`Seat | R1 position | R2 revision | Shifted? | Moved toward`)
   - `## Consensus after debate (R2)` and `## Surviving disagreements`
   - `## Anchoring watch` (flag if R2 converged passively on one seat's framing)

---

## Follow-Up Mode (`/council follow-up <seat> <question>`)

Replay shared context into the target seat using the most recent `docs/council-sessions/YYYY-MM-DD-<slug>/`:
1. Assemble `## Original question`, `## Your answer`, `## What the other seats said` (1–2 line summary per peer), and `## Follow-up question`.
2. Write it to `$D/followup-<seat>-<N>.md` and run `council.py run $D/followup-<seat>-<N>.md --out $D/followup-<seat>-<N> --seats <seat> --raw`.

---

## `--hats` Mode (`/council --hats <question>`)

Single-round Six Thinking Hats lens lock (Edward de Bono framework). Run directly with the built-in `--hats` flag:

```bash
council.py run $D/question.md --out $D --hats [--synthesiser anthropic|openai|google]
```

This writes `$D/{white,red,black,yellow,green}.md` and `$D/seat-status.json`, and you synthesize as **Blue Hat** in `$D/synthesis.md`. Pass `--raw` if you already prepended a custom hat prompt to the input file.

- **Multi-model mode:** assigns the 5 hats across available outside seats using the default mapping below, honestly skipping any seat whose CLI or API key is missing (or whose family matches `--synthesiser`).
- **Single-subscription CLI mode (Path A):** when 0 outside families are ready, `council.py run --hats` runs 5 isolated fresh sessions (`white`, `red`, `black`, `yellow`, `green`) on your own provider's CLI (`claude`, `codex`, or `agy`), each in its own temporary folder, and records `"kind": "same-model review"` in `seat-status.json`.
- **Subagent fallback (Path B, no CLI binary on `PATH`):** launch 5 parallel isolated `Agent` subagents using the Per-Hat Prompt Contract below, passing ONLY `question.md` and that single hat's prompt (never another hat's output). Save `$D/{white,red,black,yellow,green}.md`, write `$D/seat-status.json` with `"kind": "same-model review"`, and synthesize as Blue Hat.

Default multi-model seat-to-hat mapping:
- **White Hat** (facts, gaps, assumptions): Engineer (`DeepSeek`: evidence & citations)
- **Red Hat** (gut intuition, stakeholder impact): Validator (`OpenAI` — strong constraint adherence: name feelings without justifying them)
- **Black Hat** (mechanisms of failure, risks): Provocateur (`Kimi`: steel-manned failure modes)
- **Yellow Hat** (strongest quantified upside case): Diagnostician (`OpenAI`)
- **Green Hat** (5+ lateral alternatives & re-frame): Theorist (`Gemini`)
- **Blue Hat** (facilitation & final synthesis): Orchestrator

### Per-Hat Prompt Contract

Every hat prompt includes the shared preamble ("You are one of five parallel hats; stay strictly inside your single lens; Blue Hat synthesizes afterward") plus strict **MUST / MUST NOT** rules:
- **White:** Distinguish verified facts, reasoned inferences, assumptions, and gaps; do not advocate, propose alternatives, or synthesize.
- **Red:** Surface stakeholder reactions, gut takes, and political/emotional cost without justifying or quantifying; do not build logical arguments.
- **Black:** Order risks by `Severity x Likelihood` with concrete failure mechanisms and unexpected failure modes; do not propose mitigations or balance with upside.
- **Yellow:** Build the strongest quantified case FOR proceeding with concrete mechanisms; do not list risks or hedge.
- **Green:** Generate >=5 alternatives including 1 much smaller scope, 1 much larger scope, and 1 problem re-frame; do not evaluate which wins.

Every hat ends with: `"What the other hats might say I missed: <one sentence>"`.

### Hats Synthesis Template & Anti-Patterns

`synthesis.md` summarizes each hat (`What each hat surfaced`), contrasts tensions (`Where the hats conflict` table), gives `Recommendation (Blue Hat)` weighted by load-bearing findings (a fatal Black risk outweighs Yellow upside; a critical White gap pauses the decision), and closes with `Loose threads` for follow-up.

Watch for: **Hat drift** (e.g. Black proposing fixes -> re-prompt), **Sycophantic Yellow** (hedging instead of advocating), **Toothless Black** (vague risks without mechanism), and **Lazy Green** (minor tweaks instead of reframes).
