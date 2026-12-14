---
name: evaluate-implementation
description: >
  Evaluate delivered code or diff against its source requirements (PRD, spec, or plan)
  to verify implementation completeness, wiring, test coverage, and fidelity. Use on
  "/evaluate-implementation", "evaluate implementation", "verify implementation", or
  when grading whether code actually satisfies its spec.
allowed-tools: Read, Glob, Grep, Bash, Agent, TodoWrite
user-invocable: true
metadata:
  version: "1.0.0"
  author: eprouveze
  argument-hint: <path-to-source-spec> [path-to-diff-or-code]
---

# /evaluate-implementation — Code vs. Spec Fidelity Grader

Systematically verify that a delivered implementation (code changes, PR, diff) fully and faithfully implements its source requirements.

**Context:** `/evaluate-plan` checks prose plans against requirements. `/evaluate-implementation` checks *delivered code* against requirements. A plan can score 100% while an implementation drops half of it, leaves stubs, fails to wire callers, or skips tests.

---

## Phase 1: Identify Source of Truth and Implementation Artifacts

1. **Source of Truth (Requirements):** PRD, feature issue, `docs/plans/<slug>.md`, or explicit user request.
2. **Implementation Artifact:** `git diff origin/main...HEAD`, PR diff, or concrete source files.

---

## Phase 2: Extract Requirements Inventory

Extract every requirement from the source spec into discrete, falsifiable items:

| Category | What to Extract |
|---|---|
| **Functional behaviors** | Every capability, endpoint, handler, command |
| **Wiring & Integration** | Imports, call sites, CLI routing, hook registration, schema sync |
| **Test Verification** | Unit tests, regression guards, edge-case tests |
| **Error Handling & Fallbacks** | Validation, timeouts, fail-closed/fail-soft behavior |
| **Data & State Contracts** | Field names, types, migrations, persistence |

---

## Phase 3: Evaluate Implementation Fidelity

For each requirement, inspect the actual codebase and diff across **Coverage Status** and **5 Fidelity Dimensions**:

### Coverage Status
- **Implemented:** Fully implemented in concrete executable code.
- **Partial / Incomplete:** Missing edge cases or only partially wired.
- **Missing / Dropped:** Absent from the diff and codebase.
- **Stubbed / Misimplemented:** No-op, placeholder TODO, hardcoded fake, or contradicts spec.

### 5 Fidelity Dimensions
1. **Code Exists:** Concrete logic exists in target files (no placeholders/TODOs).
2. **Wired Up:** Exported functions/routes/components are imported and actively invoked by callers.
3. **Tested:** Verified by dedicated test assertions that execute the new logic.
4. **Behavior Match:** Logic matches spec semantics (no bypassed guards or hardcoded returns).
5. **No Plan Drop:** Intent from the plan is preserved in the actual diff.

---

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

Implementation Coverage Score: [X]%
Wiring & Test Integrity:       [PASS | WARN | FAIL]
```

List every Partial, Missing, or Stubbed item with exact `file:line` references and concrete remediation steps. Do not sign off until critical wiring and test gaps are resolved.
