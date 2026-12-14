---
name: auto-validate
description: Gate-first build pattern — write the proof-of-done validation gate BEFORE building, then build against it and loop on failure. Use on '/auto-validate', 'gate-first', 'validate against a gate'.
allowed-tools:
  - Bash
  - Read
  - Write
  - Edit
  - Glob
  - Grep
---

# /auto-validate — Gate-First Build Pattern

Write a concrete, checkable proof-of-done gate **before** any implementation starts. Build against that gate. Run the gate after building. Loop back on failure (bounded, never silently forever). This replaces "looks done" self-assessment with an explicit, pre-committed completion signal.

## When to Use

- **High-stakes builds** where a wrong "looks done" call is expensive (payment flows, auth, migrations, API contracts).
- **Delegated builds** (`/codex-write`) where you need an objective check on the delegated output.
- **Multi-file features** where "done" is ambiguous and scope creep is likely.
- **Regression-prone areas** where previous "completed" work turned out to be broken.

## When NOT to Use

- **Routine 5-line fixes** where gate authoring overhead outweighs risk.
- **Pure exploration** before you know what "done" looks like.
- **When comprehensive tests already cover the acceptance criteria** — just run the existing suite.

---

## Protocol

### Phase 1: Gate Authoring (BEFORE any build)

Write a concrete, checkable gate defining "done":

| Task type | Gate format | Example |
|---|---|---|
| Code feature/fix | Test file in the test suite | `tests/test_new_feature.py` |
| Config/infra change | Validation script | `scripts/validate-config.sh` |
| Spec/design doc | Checklist | `docs/gates/<slug>-gate.md` |
| Multi-part feature | Checklist + test file | Both |

**Rules:**
1. **Write the gate before touching build code.** Pre-commitment prevents post-hoc rationalization.
2. **Make every criterion binary (pass/fail).** Never "works correctly"; always "returns 200 with JSON containing `id`."
3. **Include negative criteria.** State what must *not* happen (e.g., "does not modify `auth.py`", "does not add runtime dependencies").
4. **Save to a durable path** (`docs/gates/<slug>-gate.md` or test suite, never `/tmp`).
5. **Keep it sharp:** 5–8 concrete criteria beat 20 vague ones.

### Phase 2: Build Against the Gate
Implement the feature or delegate it, keeping the gate read-only during implementation unless a requirement itself changes (in which case state why explicitly).

### Phase 3: Run & Loop (Bounded, Max 3 Iterations)
1. Execute the test suite / validation script / checklist checks.
2. On failure, fix only the failing gap and re-run the full gate.
3. If still failing after 3 attempts, stop and report the exact blocker rather than weakening the gate.
