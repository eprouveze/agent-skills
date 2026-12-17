---
name: evaluate-plan
description: "Audit an implementation plan against its source spec for coverage, contradictions, and task readiness across 3 independent gates. Use when asked to 'evaluate plan', 'verify plan', 'check the plan', or 'plan coverage'."
allowed-tools: Read, Glob, Grep, Bash, Agent, TodoWrite
user-invocable: true
effort: high
metadata:
  author: Emmanuel Prouveze
  version: "2.1.0"
  last-updated: "2026-12-17"
  last-consolidated: "2026-06-04"
  argument-hint: <path-to-source-document>
---

# /evaluate-plan — Three-Gate Plan Audit

Verify that a plan preserves its source requirements AND their intent on **three unblended gates** (a high coverage score never hides a contradiction):

| Gate | Question | Runs |
|---|---|---|
| **A. Coverage** | Is every positive source requirement addressed at full strength? | Always |
| **B. Consistency** | Does any section contradict, narrow, or obsolete the governing intent? | Always |
| **C. Readiness** | Does every P0/P1 & `Boundaries` requirement trace to a task, owner, and observable exit check? | Implementation-handoff plans |

## Phases

1. **Phase 0 — Source Precedence:** Rank statements by authority and recency (`human` words/quotes > agent-written docs; latest explicit correction wins). Separate governing architecture from pilots/examples, mark superseded statements, and write a `<=10`-line **Governing Intent** block. Stop and ask on irresolvable `BLOCKED/AMBIGUOUS` conflicts.
2. **Phase 1 — Source of Truth:** Locate PRD, spec, transcript, or reconstruct exact requirements from conversation. Missing source requirements are gaps even if the plan's alternative looks reasonable.
3. **Phase 2 — Extract Requirements Inventory:** Break bundled items into atomic lines (including UX feel, implicit behaviors like Spotlight's hotkey/escape/fuzzy, errors, and `Boundaries`). Tag `negative` (non-goals/forbidden behaviors; split mixed items into positive + `negative`), `pilot`, and `superseded`.
4. **Phase 3 — Gate A (Coverage):** Score non-superseded, non-negative items as `Covered` (full strength — narrowed quantifiers like "every" -> "some" drop to `Partial`), `Partial`, `Missing`, or `Misinterpreted`. Never double-count contradictions here.
5. **Phase 3B — Gate B (Contradiction & Legacy-Framing Sweep):** Run as a fresh subagent (`Agent` tool in Claude; fresh isolated subprocess or top-to-bottom adversarial re-read in Codex/Antigravity) given ONLY Governing Intent, `negative`/`pilot`/`superseded` tags, and the plan path. Check opening frame, purpose-vs-pilot, part-vs-whole, stale terms, reintroduced non-goals, authority leaks, and acceptance mismatch. Reclassify pure omissions out of Gate B before scoring.
6. **Phase 4 & 4B — Report & Readiness Trace:** Lead with Verdict (`COVERAGE`, `CONSISTENCY`, `READINESS`, `OVERALL`), then detailed tables/templates per [references/report-templates.md](references/report-templates.md).
7. **Phase 5 & 6 — Replan & Re-evaluate:** Patch gaps and rewrite contradictions **in place** (never append corrections after stale decisions) without asking unless genuine ambiguity blocks. Re-run Gates A–C + grep for removed superseded terms until `COVERAGE >= 95%`, `CONSISTENCY: PASS`, and `READINESS: PASS` (or remaining gaps are explicitly accepted).

## Gotchas

- **Never blend Gate A into Gate B:** A 97% coverage plan with a stale opening Decision block is `NOT READY`.
- **Reclassification discipline:** Missing acceptance criteria belong in Gate C (Readiness), not Gate B (Consistency).
- **Golden verification:** After modifying this skill, validate against `golden/` (`01-explicit-feature-drop` .. `05-why-dropped`).
