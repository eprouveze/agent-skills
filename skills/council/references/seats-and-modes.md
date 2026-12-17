# Council Reference: Seats, Invocation & Special Modes

Detailed reference split out from `SKILL.md` for progressive disclosure.

## Configuration & Seat Invocation

Environment variables (all optional):

| Variable | Default | Notes |
|---|---|---|
| `COUNCIL_THEORIST_MODEL` | `gemini-3-pro` (or latest `agy models`) | Antigravity CLI (`agy`) via Google auth |
| `COUNCIL_VALIDATOR_MODEL` | `gpt-5.5` (or `gpt-6.3-astra`) | Codex CLI via ChatGPT auth |
| `COUNCIL_VALIDATOR_EFFORT` | `xhigh` | `low` / `medium` / `high` / `xhigh` |
| `COUNCIL_PROVOCATEUR_MODEL` | `kimi-k2.6` (or `kimi-k3.1-pro`) | Moonshot OpenAI-compatible API (`KIMI_API_KEY`) |
| `COUNCIL_DIAGNOSTICIAN_MODEL` | `gpt-5.5` (or `gpt-6.3-astra`) | Codex CLI via ChatGPT auth |
| `COUNCIL_DIAGNOSTICIAN_EFFORT` | `xhigh` | `low` / `medium` / `high` / `xhigh` |
| `COUNCIL_ENGINEER_MODEL` | `deepseek-v4` (or `deepseek-flash`) | DeepSeek API (`DEEPSEEK_API_KEY`) |
| `COUNCIL_ENGINEER_THINKING` | `1` | Thinking / R1 reasoning toggle |

Optional extra seats if you want broader provider diversity (`XAI_API_KEY` for Grok, `MINIMAX_API_KEY` for MiniMax, `ZAI_API_KEY` for GLM) follow the same OpenAI-compatible curl pattern; fail gracefully and note `Unavailable` when a key is unset.

### CLI & API Invocation Patterns

- **Antigravity (`agy`):** Always redirect stdin to avoid TTY deadlock and capture stderr cleanly:
  ```bash
  agy -p "$(cat /tmp/council-question.txt)" --model "${COUNCIL_THEORIST_MODEL:-gemini-3-pro}" </dev/null > "$D/theorist.md"
  ```
- **Codex (`codex exec`):** Read-only sandbox, JSONL output parsed for `agent_message`:
  ```bash
  codex exec "$(cat /tmp/council-question.txt)" -s read-only -c "model_reasoning_effort=\"${COUNCIL_VALIDATOR_EFFORT:-xhigh}\"" --json 2>"$D/validator.err" > "$D/validator.jsonl"
  ```
- **OpenAI-compatible curl (Moonshot / DeepSeek):** Write JSON payload to disk first with `jq -n --rawfile` or Python `json.dump`, verify file exists, then curl:
  ```bash
  jq -n --rawfile q /tmp/council-question.txt \
    '{model: env.MODEL, messages: [{role: "user", content: $q}], temperature: 1}' > "$D/provocateur.payload.json"
  curl -sS https://api.moonshot.ai/v1/chat/completions \
    -H "Content-Type: application/json" \
    -H "Authorization: Bearer $KIMI_API_KEY" \
    -d @"$D/provocateur.payload.json" \
    | jq -r '.choices[0].message.content // empty' > "$D/provocateur.md"
  ```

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
- Field Engineer: <one verifiable line>

## Consensus (agreed by majority)
- <point agreed by majority> (<k> of <N>: <seat names>)

## Disagreements
| Topic | Theorist | Validator | Provocateur | Diagnostician | Field Engineer |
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
1. **Round 1:** Run standard 5 seats blind in parallel; save into `$D/r1/<seat>.md` (or `$D/<seat>.md`).
2. **Round 2:** Build `$D/r2-prompt.md` containing `question.md` + every Round 1 answer under `### <Seat> (Round 1)` headers, asking each seat:
   - Do you stand by your Round 1 position?
   - What did another seat see that you missed? (Name the seat.)
   - What do you disagree with, and why? (Name the seat.)
   - What is your revised recommendation?
   Launch all seats in parallel into `$D/r2/<seat>.md`.
3. **Synthesis:** Weight R2 more heavily than R1 and include:
   - `## What shifted between rounds` table (`Seat | R1 position | R2 revision | Shifted? | Moved toward`)
   - `## Consensus after debate (R2)` and `## Surviving disagreements`
   - `## Anchoring watch` (flag if R2 converged passively on one seat's framing)

---

## Follow-Up Mode (`/council follow-up <seat> <question>`)

Replay shared context into the target seat using the most recent `docs/council-sessions/YYYY-MM-DD-<slug>/`:
1. Assemble `## Original question`, `## Your answer`, `## What the other seats said` (1–2 line summary per peer), and `## Follow-up question`.
2. Re-invoke that seat (or resume its CLI session if captured) and save as `$D/followup-<seat>-<N>.md`.

---

## `--hats` Mode (`/council --hats <question>`)

Single-round Six Thinking Hats lens lock (Edward de Bono framework). Prepend the matching hat prompt above `question.md`, run all five seats in parallel into `docs/council-sessions/YYYY-MM-DD-<slug>-hats/{white,red,black,yellow,green}.md`, and synthesize as **Blue Hat** (`synthesis.md`).

Default seat-to-hat mapping:
- **White Hat** (facts, gaps, assumptions): Field Engineer (`DeepSeek` thinking ON — evidence & citations)
- **Red Hat** (gut intuition, stakeholder impact): Validator (`OpenAI` — strong constraint adherence: name feelings without justifying them)
- **Black Hat** (mechanisms of failure, risks): Provocateur (`Kimi` thinking OFF — steel-manned failure modes)
- **Yellow Hat** (strongest quantified upside case): Diagnostician (`OpenAI` or optional `Grok`)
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
