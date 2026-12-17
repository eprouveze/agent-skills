---
name: evaluate-implementation
description: "Verify delivered code or diffs against PRDs, specs, or plans for wiring, tests, and fidelity. Use on 'evaluate-implementation', 'evaluate implementation', 'verify implementation', or 'implementation coverage'."
allowed-tools: Read, Glob, Grep, Bash, Agent, TodoWrite
user-invocable: true
effort: high
context: fork
metadata:
  author: Emmanuel Prouveze
  version: "1.1.0"
  last-updated: "2026-12-17"
  last-consolidated: "2026-12-17"
  argument-hint: <path-to-source-spec> [path-to-diff-or-code]
---

# /evaluate-implementation — Code vs. Spec Fidelity Grader

Systematically verify that a delivered implementation (code changes, PR, diff) fully and faithfully implements its source requirements. `/evaluate-plan` checks prose plans; `/evaluate-implementation` checks **delivered code** for existence, caller wiring, real test assertions, and spec fidelity.

## Phase 1: Identify Source of Truth & Diff

1. **Source of Truth:** PRD, feature issue, `docs/plans/<slug>.md`, or explicit user requirements.
2. **Implementation Artifact:** Run `git fetch origin` (if checking against `origin/main`) and inspect `git diff --stat origin/main...HEAD`, `git diff`, or concrete target files.

## Phase 2: Extract Requirements Inventory

Break the source spec into discrete, falsifiable requirement items across:
- **Functional behaviors:** Every capability, endpoint, CLI flag, or handler
- **Wiring & integration:** Imports, call sites, route registration, hooks, schema sync
- **Test verification:** Unit tests, edge-case assertions, regression guards
- **Error handling & fallbacks:** Validation, timeouts, fail-closed/fail-soft paths
- **Data & state contracts:** Field names, types, migrations, persistence

## Phase 3: Evaluate Implementation Fidelity

Check each item on **Coverage Status** and **5 Fidelity Dimensions**:

- **Implemented (`1.0`):** Concrete, wired, tested code matching spec semantics.
- **Partial (`0.5`):** Missing edge cases, missing tests, or only partially wired.
- **Missing (`0`):** Absent from the diff and codebase.
- **Stubbed / Misimplemented (`0`):** Placeholder TODO, no-op, hardcoded fake, bypassed guard, or contradicts spec.

**5 Fidelity Dimensions:** (1) Code exists (no stubs), (2) Wired up (actually imported and invoked by callers), (3) Tested (real assertions executing new logic, not mocked-away contracts), (4) Behavior matches spec semantics, (5) No silent plan drops.

## Phase 4: Implementation Fidelity Report

```text
IMPLEMENTATION FIDELITY REPORT
==============================
Source Spec:    [spec path]
Target Diff:    [branch / commit range]
Total Req Items: [N]

  Implemented:              [n] ([%])
  Partial:                  [n] ([%])
  Missing:                  [n] ([%])
  Stubbed / Misimplemented: [n] ([%])

Implementation Coverage Score: [X]%    # (Implemented + 0.5 * Partial) / Total * 100
Wiring & Test Integrity:       [PASS | WARN | FAIL]
```

Include an itemized table (`# | Requirement | Status | Wired? | Tested? | Location (file:line) | Notes`) plus concrete remediation entries (`Severity | Gap | Fix`) for every Partial, Missing, or Stubbed item.

## Phase 5: Verdict & Convergence

- **ACCEPT:** Score `>= 90%`, `0` Missing P0 items, all critical paths wired and tested.
- **REVISE:** Score `70–89%` or non-critical wiring/test gaps — fix gaps or track explicit remediation tasks.
- **REJECT:** Score `< 70%` or core requirements stubbed/missing — rework before merge.

If fixing in the same session, close every High/Medium remediation item and re-run Phases 3–5 until reaching **ACCEPT**; never sign off on a partial diff as complete while High gaps remain unresolved.

## Gotchas

- **Stale diff base:** Fetch `origin` or compare against the actual merge-base so merged commits aren't missed or misattributed.
- **Test theater:** A matching test file proves nothing if assertions mock out the contract or ignore error paths — open and read the assertions.
- **Unwired exports:** Passing unit tests on a helper still fail **Wired Up** if production routes/callers never invoke it.
