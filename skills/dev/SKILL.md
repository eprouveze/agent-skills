---
name: dev
description: "Unified 7-stage feature lifecycle: brainstorm, plan, evaluate-plan, implement/auto-validate, evaluate-implementation, review, and learn. Backed by docs/plans/<slug>.state.json. Use on 'dev', 'build X', or 'ship this feature'."
allowed-tools: Read, Write, Edit, Glob, Grep, Bash, Agent, TodoWrite
user-invocable: true
effort: high
metadata:
  author: Emmanuel Prouveze
  version: "2.1.0"
  last-updated: "2026-12-17"
  last-consolidated: "2026-12-17"
---

# /dev — Unified 7-Stage Feature Lifecycle

Harness-agnostic workflow (Claude Code, Codex CLI, Antigravity) from idea to reviewed, verified, and compounded code. Backed by `docs/plans/<slug>.md` and `docs/plans/<slug>.state.json` so progress survives context compaction and multi-session handoffs.

```text
brainstorm -> plan -> evaluate-plan (>=90%) -> implement/auto-validate -> evaluate-implementation (ACCEPT) -> review (P1=0) -> learn
```

## Modes

| Mode | When to Use | Auto-Skipped Stages |
|---|---|---|
| `full` (default) | Multi-file features, non-trivial architecture | None (`brainstorm` skippable if PRD is crisp) |
| `single-session` | End-to-end build in a single session | `brainstorm` |
| `light` | Small 2–3 file changes (still gated on tests + review + learn) | `brainstorm`, `evaluate-plan` |

Initialize `docs/plans/<slug>.state.json` at start:
`{ "slug": "<slug>", "mode": "full", "stage": "brainstorm", "gates": {} }`.

Keep **Spec & State** (`docs/plans/<slug>.md` + `.state.json`) separate from ephemeral session checklists (`TodoWrite` / task list) — never duplicate full specs into scratch items.

---

## The 7 Stages (Gate-Enforced)

### Stage 1: `brainstorm`
- If requirements or trade-offs are ambiguous, explore **WHAT** and **WHY** before **HOW** (or run `/socratic` to clarify intent with questions first).
- If a clear PRD/spec already exists, record `brainstorm: "skipped (spec defined)"` in `<slug>.state.json` and advance.

### Stage 2: `plan`
- Run `/plan` (research-first parallel exploration) -> `docs/plans/<slug>.md`.
- **Persistent state check:** If modifying databases, uploads, secrets, or external accounts, specify backup/restore and rollback paths.
- **Limits & real sizes:** Document hosting/runtime hard limits (timeouts, subrequest caps, payload sizes) and realistic production data sizes — each gets tested in Stage 4.
- Wait for user approval on non-trivial scope before implementing.

### Stage 3: `evaluate-plan` (Gate: Coverage >= 90%, Consistency PASS)
- Run `/evaluate-plan` against the source request/PRD and patch coverage gaps or contradictions in place **before** coding.
- Record score and gate result in `<slug>.state.json`; do not proceed below `90%`.

### Stage 4: `implement` (TDD + Optional `/auto-validate`)
- Work in an isolated feature branch or git worktree (`git checkout -b feat/<slug>` or `git worktree add`).
- **High-stakes gate (`/auto-validate`):** For payments, auth, migrations, or delegated builds (`/codex-write`), write the proof-of-done gate (`docs/gates/<slug>-gate.md` or automated test suite) *before* implementation code.
- **Test-first ordering:** Demonstrate the failing test first (Red), then implement to pass (Green). Test at realistic production data sizes (not just 1–3 fixture rows) and enforce runtime limits in tests.
- Verify type-check, tests, lint, and build pass before advancing.

### Stage 5: `evaluate-implementation` (Gate: `ACCEPT` or Converge)
- Run `/evaluate-implementation` against `docs/plans/<slug>.md` and `git diff` to check existence, caller wiring, edge-case coverage, and anti-stub fidelity.
- If `REVISE` / `REJECT`, resolve gaps before moving to Stage 6.

### Stage 6: `review` (Gate: `P1 = 0`)
- Run `/second-opinion` (or `/fusion` for high-stakes diffs) with a cross-family reviewer and fix every blocking / `[P1]` finding before merging.

### Stage 7: `learn` (Compound)
- Record non-obvious gotchas, architectural decisions, or reusable patterns in `docs/solutions/` (or project memory) and mark `stage: "completed"` in `<slug>.state.json`.

## Anti-Patterns & Gotchas

- **Code-then-test:** Always verify a failing test before writing implementation code.
- **Toy-size fixtures:** 1–3 row fixtures miss production N+1, pagination, and timeout limits.
- **Skipping mechanical gates:** Never mark a feature complete without `evaluate-plan`, tests, and cross-model review passing.
