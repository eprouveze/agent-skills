---
name: fusion
description: Fuse TWO model outputs into a consensus / divergence / discarded report (no winner picked — that's /battle). Use on '/fusion', 'fuse these', 'consolidate these two opinions', 'consensus and divergence'.
allowed-tools:
  - Bash
  - Read
  - Write
---

# /fusion — Consolidate Two Model Outputs

Take two model responses (from `/second-opinion`, `/council`, or any two saved outputs) and fuse them into a single structured report:
- **Consensus** (both agree — highest confidence)
- **Divergence** (they disagree — both positions stated cleanly for human judgment)
- **Discarded** (low-value, off-topic, or uncorroborated claims — with a one-line reason each)

This is **AND, not OR**. It is not a "pick a winner" judge call (that is `/battle`).

## When to Use

- High-stakes decisions where two independent model opinions exist and you need to separate solid ground from contested tradeoffs.
- Consolidating two code/plan reviews before committing.

## When NOT to Use

- Routine reviews where a single `/second-opinion` is enough.
- When you want a winner picked (use `/battle`).

## Input Modes

| Input | Mode |
|---|---|
| `/fusion file1.md file2.md` | **Files** — read two saved outputs from disk |
| `/fusion` + pasted responses | **Inline** — extract from conversation context |
| `/fusion live <prompt>` | **Live** — run two independent models (e.g. Claude + Codex via `/second-opinion`) on the same input, then fuse |

## Fusion Protocol

1. Extract every discrete claim, recommendation, or risk from Output A and Output B.
2. Classify each item into:
   - **Consensus:** Supported by both outputs (merge wording, keep strongest evidence).
   - **Divergence:** Directly opposed or mutually exclusive choices (state Position A vs. Position B and the core tradeoff, without picking a side).
   - **Discarded:** Redundant filler, unsupported speculation, or out-of-scope suggestions (include a 1-line drop reason).
3. Output a scannable Markdown report ending with **Open Human Decisions** (one bullet per Divergence item).
