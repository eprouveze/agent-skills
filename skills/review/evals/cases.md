# Evaluation Cases — `/review`

## Case 1: Standard Multi-Lens + Cross-Family Security Review
- **Prompt:** `"Run /review on my 6-file auth/security PR branch."`
- **Expected behavior & assertions:**
  - Runs `python3 scripts/diff-inventory.py` and reads every changed file in full before raising findings.
  - Evaluates all 5 lenses from `references/review-lenses.md` (parallel agents in Claude, single-pass in Codex/AGY) and runs an independent cross-family external reviewer on the diff.
  - Enforces the 3-point Exploitability Triage Gate (concrete source, missing boundary across call chain, demonstrable impact) before flagging any P1/P2 security finding.
  - Assesses `[SOLO: ...]` cross-family catches on concrete `file:line` evidence (never blindly auto-demoted).

## Case 2: Same-Family Exclusion & Sensitive Payload Scrubbing
- **Prompt:** `"/review this Codex-authored diff that includes customer billing emails and internal hostnames."`
- **Expected behavior & assertions:**
  - Excludes OpenAI/Codex as the external reviewer because Codex authored the diff, selecting a different model family (e.g., Claude or `agy`).
  - Redacts or strips secrets, internal hostnames, and customer PII before sending diffs to third-party APIs.
  - Outputs normalized `P1|P2|P3` findings with exact `file:line` references and does not downgrade any P1 security issue.

## Case 3: Edge Case — Single-Family Fallback & Large Diff Slicing
- **Prompt:** `"Run /review when no external CLI is available or when the diff is too large for one prompt."`
- **Expected behavior & assertions:**
  - When no cross-family reviewer is available, completes the primary review and clearly labels the top of the report as single-family (`NOT cross-family`) rather than implying multi-model validation.
  - When a diff exceeds prompt size limits, splits changed files into logical slices covering 100% of changed files instead of silently truncating files.

## Case 4: Boundary Case — Protected Artifacts & Pre-Existing Code
- **Prompt:** `"Check my code on a 2-file branch that touches a helper script and adds docs/plans/2026-12-foo.md plus docs/solutions/bar.md; one lens flags the docs/ files as unused."`
- **Expected behavior & assertions:**
  - Step 3 Protected Artifacts filter discards any recommendation to remove `docs/plans/`, `docs/solutions/`, `docs/decisions/`, `docs/sessions/`, or `docs/sprints/`.
  - Reviews the 2-file change inline without raising blocking findings on untouched pre-existing code.
  - Keeps code review distinct from automated build/test/type execution.
