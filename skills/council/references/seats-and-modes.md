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
| `COUNCIL_CLAUDE_MODEL` | the Claude Code default | audience, sceptic, builder (used only when no other company can answer) |

In this file `council.py` means `python3 scripts/council.py`, run from this skill's folder. Retry one seat at a time: two retries at once in the same folder can overwrite each other's status.

`council.py run` options: `--seats a,b` (only these), `--timeout 600` (seconds per seat), `--max-tokens 6000` (limit for the API seats), `--synthesiser` (which family writes the synthesis: its seats are not asked), `--raw` (send the file as it is, for the modes below that bring their own role).

To add another OpenAI-compatible provider, add a row to `SEATS` and a role to `ROLES` in `scripts/council.py`.

## Synthesis Template

```markdown
# Council Synthesis — <date>

## Question
<one-sentence statement of the decision>

## Seats: <N> of <M> answered
## Seat positions
- Theorist: <one verifiable line>
- Validator: <one verifiable line>
- Provocateur: <one verifiable line>
- Diagnostician: <one verifiable line>
- Engineer: <one verifiable line>

## Consensus (agreed by majority)
- <point agreed by majority> (<k> of <N>: <seat names>)

## Disagreements
| Topic | Theorist | Validator | Provocateur | Diagnostician | Engineer |
|---|---|---|---|---|---|
| ... | ... | ... | ... | ... | ... |

## Recommendation
<the orchestrator's synthesis based on all answering seats + evidence>

## Seats that did not answer
- <seat>: <reason, or "None">
```

---

## `--collab` Mode (`/council --collab <question>`)

Two-round adversarial debate.
1. **Round 1:** `council.py run $D/question.md --out $D/r1`.
2. **Round 2:** Build `$D/r2-prompt.md` containing `question.md` + every Round 1 answer under `### <Seat> (Round 1)` headers, asking each seat:
   - Do you stand by your Round 1 position?
   - What did another seat see that you missed? (Name the seat.)
   - What do you disagree with, and why? (Name the seat.)
   - What is your revised recommendation?
   Then `council.py run $D/r2-prompt.md --out $D/r2` (without `--raw`, so that each seat keeps its role). A very long prompt (over about 120 KB) does not fit the theorist's command line on Linux: shorten the Round 1 answers.
3. **Synthesis:** Weight R2 more heavily than R1 and include:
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

Single-round Six Thinking Hats lens lock (Edward de Bono framework). Prepend the matching hat prompt above `question.md`, run each hat with `council.py run <hat>-prompt.md --out <session-dir>/<hat> --seats <seat> --raw` and collect the answers in `docs/council-sessions/YYYY-MM-DD-<slug>-hats/{white,red,black,yellow,green}.md`, and synthesize as **Blue Hat** (`synthesis.md`).

Default seat-to-hat mapping:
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
