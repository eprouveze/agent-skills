# Evaluate Plan — Report Formats, Gate C Trace & Anti-Patterns

## 4a. Verdict Header (Always First)

```text
COVERAGE:     [X]%  PASS|FAIL        (PASS >=95% or remaining gaps user-accepted)
CONSISTENCY:  PASS|FAIL — [n] High, [n] Medium, [n] Low contradictions
READINESS:    PASS|PARTIAL|FAIL|N/A — [n] P0/P1 untraced, [n] weak, [n] TBD
OVERALL:      READY | NOT READY ([which gates failed])
```

- **Readiness PASS:** all P0/P1 + `Boundaries` items `Traced` or `TBD`. Any `Untraced` P0 or `Boundaries` item = `FAIL`.

## 4b. Coverage Summary & Score Formula

`Coverage Score = (Covered + 0.5 * Partial) / Total * 100` (`Misinterpreted` = 0; `superseded` and `negative` excluded from Total).

```text
COVERAGE REPORT
Source: [document or conversation]
Plan:   [plan path]
Total requirements: [N]
  Covered:        [n] (%)
  Partial:        [n] (%)
  Missing:        [n] (%)
  Misinterpreted: [n] (%)
```

## 4c–4e. Itemized Finding Shapes

- **Missing/Misinterpreted:** `Missing: <summary>` | `Source: "<quote>"` | `Impact: High/Medium/Low` | `Why it matters: <1 sentence>`
- **Partial:** `Partial: <summary>` | `Covered: ...` | `Gap: ...`
- **Contradiction (Gate B):** `Contradiction: <summary>` | `Plan says: "<quote>" (section)` | `Governs: "<quote>"` | `Impact: High/Medium/Low` | `Why it matters: <what builds wrong>`
- **Top Gaps:** Prioritize the 5–10 highest-impact gaps most likely to cause a visibly incomplete build.

## Phase 4B: Readiness Trace Table (Gate C)

For every P0/P1 and `Boundaries` requirement:

| Requirement | Plan section | Task / milestone | Dependency | Owner / authority | Acceptance evidence | Status |
|---|---|---|---|---|---|---|

Statuses: `Traced` (task + failing-if-unmet exit check + owner), `Weak` (check could pass while requirement fails), `TBD` (deferred with owner + unblock condition), `Untraced`.

## Anti-Patterns
- Accepting the plan's framing as truth over the source
- Equating presence with precedence (stale header beats lower summary)
- Leaving superseded terms in governing sections or appending addenda instead of rewriting in place
- Treating agent-written decisions as human/user decisions
- Skipping implicit requirements ("like Spotlight") or bundling atomic items ("user management")
