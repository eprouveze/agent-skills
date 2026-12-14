---
name: dev
description: "Unified 7-stage feature lifecycle: brainstorm, plan, evaluate-plan, implement/auto-validate, evaluate-implementation, review, and learn. Backed by a local docs/plans/<slug>.state.json tracker. Use on '/dev', 'build X', 'ship this feature'."
allowed-tools: Read, Write, Edit, Glob, Grep, Bash, Agent, TodoWrite
user-invocable: true
metadata:
  version: "2.0.0"
  author: eprouveze
---

# /dev — Unified 7-Stage Feature Lifecycle

One structured workflow from idea to reviewed, verified, and compounded code, backed by `docs/plans/<slug>.md` and `docs/plans/<slug>.state.json` so progress survives context compaction and multi-session work.

```
brainstorm ──▶ plan ──▶ evaluate-plan (≥90%) ──▶ implement/auto-validate ──▶ evaluate-implementation ──▶ close (/review + learnings)
```

## Modes

| Mode | When to use | Skipped stages |
|---|---|---|
| `full` (default) | Multi-file features, non-trivial architecture | None (`brainstorm` optional if PRD is crisp) |
| `single-session` | End-to-end build in one session | `brainstorm` |
| `light` | Small 2–3 file changes (still gated on tests + review) | `brainstorm`, `evaluate-plan` |

Initialize `docs/plans/<slug>.state.json` at start with `{ "slug": "<slug>", "mode": "full", "stage": "brainstorm", "gates": {} }`.

---

## The 7 Stages

### Stage 1: `brainstorm`
- If requirements or trade-offs are ambiguous, explore **WHAT** and **WHY** before **HOW** (or use `/socratic` to clarify intent with questions first).
- If requirements are already crisp, record `brainstorm: skipped` in `<slug>.state.json` and move to Stage 2.

### Stage 2: `plan`
- Run `/plan` (research-first parallel exploration) -> `docs/plans/<slug>.md`.
- Explicitly document:
  - **Persistent state & backups** if touching databases, uploads, or auth.
  - **Hosting / runtime limits** and realistic production data sizes (each gets a test in Stage 4).
- Wait for human approval on non-trivial scope before building.

### Stage 3: `evaluate-plan` (Gate: score >= 90%)
- Run `/evaluate-plan` against the original request/PRD and close coverage gaps **before** writing implementation code.
- Record the score in `<slug>.state.json`. Do not proceed below `90%`.

### Stage 4: `implement` (TDD + optional `/auto-validate`)
- Work in a clean feature branch or git worktree (`git checkout -b feat/<slug>`).
- **High-stakes gate (`/auto-validate`):** For payments, auth, migrations, or delegated builds (`/codex-write`), write the proof-of-done gate (`docs/gates/<slug>-gate.md` or test suite) *before* writing implementation code.
- Run the full relevant test suite and linter before advancing.

### Stage 5: `evaluate-implementation`
- Run `/evaluate-implementation` against `docs/plans/<slug>.md` and `git diff` to verify code existence, caller wiring, edge-case coverage, and fidelity (no stubs or dropped requirements).

### Stage 6: `review`
- Run `/second-opinion` (or `/fusion` for high-stakes diffs) and resolve all blocking/P1 issues before merging.

### Stage 7: `learn` (Compound)
- Record non-obvious gotchas, architectural decisions, or reusable patterns in `docs/solutions/` (or project memory) so future sessions start smarter.
