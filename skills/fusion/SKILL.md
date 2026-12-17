---
name: fusion
description: "Fuse TWO model outputs into a consensus / divergence / discarded report (no winner picked — that's battle). Use on 'fusion', 'fuse these', 'consolidate these two opinions', or 'consensus and divergence'."
allowed-tools:
  - Bash
  - Read
  - Write
user-invocable: true
effort: medium
metadata:
  author: Emmanuel Prouveze
  version: "1.0.0"
  last-updated: "2026-12-17"
  last-consolidated: "2026-12-17"
---

# /fusion — Consolidate Two Model Outputs

Take two model responses (from `/second-opinion`, `/council`, or saved files) and fuse them into **Consensus** (both agree independently), **Divergence** (genuine disagreement flagged for human judgment), and **Discarded** (low-value or uncorroborated with one-line reason). **AND, not OR** — `/fusion` never picks a winner (that is `/battle`).

## When to Use / Skip

- **Use for:** High-stakes decisions with two independent model opinions where wrong calls are costly; consolidating two code/plan reviews before committing.
- **Do NOT use for:** Routine reviews answered by one `/second-opinion`, picking a winner (use `/battle`), or when only one opinion exists.

## Input Modes

| Input | Mode | Action |
|---|---|---|
| `fusion file1.md file2.md` | **Files** | Verify both files exist and are non-empty (`[ -s "$f" ]`), read both, run protocol. |
| `fusion` + pasted responses | **Inline** | Extract and label Source A vs Source B; ask if ambiguous. |
| `fusion live <prompt>` | **Live** | Run two distinct model CLIs (e.g. Codex + `agy`) in parallel, then fuse — see [references/templates.md](references/templates.md). |

Full Live-mode bash commands and the durable report template live in [references/templates.md](references/templates.md).

## Fusion Protocol

1. **Read both outputs in full** — every claim, recommendation, and caveat.
2. **Classify every discrete claim:**

| Classification | Criteria |
|---|---|
| **Consensus** | Both models independently make this claim or recommendation without seeing each other's output |
| **Divergence** | Genuine disagreement on the same topic (not merely phrasing/emphasis) |
| **Discarded** | Only one model made it AND it is low-value, off-topic, hallucinated, or uncorroborated (give a 1-line reason) |

3. **Write durable report** to `docs/fusion-sessions/YYYY-MM-DD-<slug>/fusion-report.md` (never `/tmp`) using the template in [references/templates.md](references/templates.md#fusion-report-template).
4. **Present summary in chat:** counts of consensus points, divergences needing human judgment, and discarded claims with reasons.

## Golden Rules

1. **Never resolve divergences** — state both positions and flag for human judgment.
2. **Never silently drop a claim** — every discard carries a one-line reason.
3. **Consensus first** — independent agreement is the highest-confidence signal.
4. **Label sources** — always attribute Source A vs Source B.
5. **Durable paths** — save reports to `docs/fusion-sessions/`, never `/tmp`.

## Gotchas

- **Unscrubbed external prompts:** Remove secrets, tokens, internal hostnames, and customer PII before calling external model APIs/CLIs.
- **Raw JSONL confusion:** `codex exec --json` writes JSONL events; extract `agent_message` before fusing.
- **Fake consensus:** Two runs of the same prompt/model or a single surviving model after one fails is NOT consensus — disclose single-opinion degradation if one lane fails (`<100` bytes).
