---
name: auto-validate
description: "Gate-first build pattern: write a binary proof-of-done validation gate BEFORE coding, then build against it and loop on failure (max 3 attempts). Use on 'auto-validate', 'gate-first', or 'validate against a gate'."
allowed-tools:
  - Bash
  - Read
  - Write
  - Edit
  - Glob
  - Grep
user-invocable: true
effort: medium
metadata:
  author: Emmanuel Prouveze
  version: "1.1.0"
  last-updated: "2026-12-17"
  last-consolidated: "2026-12-17"
---

# /auto-validate — Gate-First Build Pattern

Write a concrete, checkable proof-of-done gate **before** any implementation starts. Build against that gate, execute it after building, and loop on failures (capped at 3 attempts). An explicit, pre-committed external gate — never self-assessment — decides when work is done.

## Modes

| Input | Mode |
|---|---|
| `auto-validate <task>` | Full cycle: author gate -> build -> validate |
| `auto-validate gate <task>` | Gate only: write the durable gate and stop before coding |
| `auto-validate check <gate-path>` | Validate only: run an existing gate against current state |

## When to Use / Skip

- **Use for:** High-stakes builds (payments, auth, migrations, API contracts), delegated builds (`/codex-write`), multi-file features with ambiguous "done", or regression-prone areas.
- **Skip for:** Routine 5-line fixes, open-ended exploration before "done" is known, or areas already covered by a comprehensive existing test suite (just run those tests).

## Protocol

### Phase 1: Gate Authoring (BEFORE Any Build)

| Task Type | Gate Format | Durable Path |
|---|---|---|
| Code feature/fix | Executable test file | `tests/test_<feature>.py` (or repo test suite) |
| Config / infra change | Validation script | `scripts/validate-<name>.sh` |
| Spec / design / multi-part | Binary checklist (+ tests) | `docs/gates/<slug>-gate.md` |

**Rules:**
1. **Write the gate before touching build code.** Pre-commitment prevents post-hoc weakening.
2. **Every criterion must be binary (pass/fail).** Replace "works properly" with `"returns 200 with JSON body containing id"`.
3. **Include negative criteria** (what must NOT change — e.g., `"does not modify auth.py"`, `"adds zero new runtime dependencies"`).
4. **Keep it sharp:** 5–8 concrete criteria beat 20 vague ones, saved in `docs/gates/` or `tests/` (never `/tmp`).

**Checklist template (`docs/gates/<slug>-gate.md`):**
```markdown
# Gate: <task name>

## Task
<one-sentence description>

## Acceptance Criteria
- [ ] <specific binary criterion 1>
- [ ] <specific binary criterion 2>
- [ ] <negative criterion — what must NOT happen>

## Validation Method
<exact command or inspection step>
```

### Phase 2: Build Against the Gate
Implement directly or delegate (`/codex-write`). Keep the gate read-only during implementation; if a requirement itself changes, update the gate explicitly and explain why before continuing.

### Phase 3: Validation Loop (Max 3 Attempts)
1. Run the test suite / validation script / checklist checks and record concrete evidence per criterion.
2. **On PASS:** Report passed criteria + commands run, keeping both the gate file and any regression tests as durable records.
3. **On FAIL:** Fix only the failing gap and rerun the full gate. After **3 failed attempts**, stop and report the exact failing criteria, what each attempt tried, and the blocker for human review — **never weaken the gate or loop silently**.

## Gotchas & Error Handling

- **Post-hoc gates defeat the pattern:** Never soften or write acceptance criteria after implementing.
- **Vague task -> ask first:** If you cannot write a binary gate, clarify requirements before coding.
- **Missing test runner:** Fall back to a checklist + shell/HTTP assertion gate in `docs/gates/<slug>-gate.md`.
