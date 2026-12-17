# Plan — Reference Templates & Quality Checklist

## Plan File Template (`docs/plans/YYYY-MM-DD-<type>-<descriptive-name>-plan.md`)

```markdown
# [Plan Title]

**Type:** feat | fix | refactor | chore | docs
**Date:** YYYY-MM-DD
**Status:** draft | approved | in-progress | completed

## Why (FROZEN — do not rewrite during implementation)
Why this work matters, what core invariant is being protected, and the root problem being solved.
> **Invariant:** THE GRADER MUST NOT BE WRITABLE BY THE GRADED.
> The implementing agent must NOT rewrite, weaken, or reinterpret this `## Why` block during implementation. If reality diverges, stop and escalate.

## Context
Key research findings, existing patterns, and verified file paths discovered.

## Problem Statement
What needs to change and why.

## Proposed Approach
Chosen strategy and rationale (1–3 sentences).

## Implementation Steps

> **Sizing rule:** No step larger than one PR reviewable in a sitting.
> **Validation rule:** Every step MUST carry a runnable `**Validation:**` command or observable check.

### Step 1: [Description]
- **Files:** `path/to/file.ts`
- **Changes:** What specifically changes
- **Depends on:** (nothing | Step N)
- **Validation:** `npm test tests/unit/step1.test.ts`

## Risks & Mitigations
| Risk | Impact | Mitigation |
|---|---|---|
| [Risk] | [Impact] | [Mitigation] |

## Success Criteria
- [ ] What "done" looks like
- [ ] How we verify it works

## Out of Scope
Things deliberately omitted and why.
```

## Detail Levels
- **Minimal (3–5 files):** Problem statement, steps with verified file paths + validation, success criteria.
- **Standard (5–15 files):** Context, problem statement, rationale, steps, technical considerations, acceptance criteria, risks/mitigations.
- **Comprehensive (15+ files):** Executive summary, detailed analysis, phased design, alternatives rejected, DB/API schema changes, testing + rollout strategy.

## Plan Quality Checklist
- [ ] Frozen `## Why` block sits at Position 1
- [ ] Every step references verified files and carries a runnable `**Validation:**` check
- [ ] Past solutions in `docs/solutions/` checked
- [ ] Open questions resolved before implementation begins
