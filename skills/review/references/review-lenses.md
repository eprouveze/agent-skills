# /review — Agent Lenses, Deep Dive & Report Template

## 5 Parallel Review Lenses

When scope triggers parallel agents (Medium: 2–3 agents; Large: all 5) — or run all 5 lenses in one structured pass when parallel subagents are unavailable — examine every changed file in full through these lenses (augmented by `.claude/brand.json -> review_checks` when present):

### 1. Security Reviewer
- **Injection risks:** SQL injection, XSS, command injection, path traversal, and **LLM prompt injection** (untrusted user/web/email content concatenated into system or tool-dispatch prompts without framing/sanitization).
- **Auth/authz gaps:** Missing auth checks, bypassed access control, **IDOR / BOLA** (object lookup by user-supplied ID without ownership/tenant check), exposed admin routes.
- **Database isolation:** Missing or overly permissive RLS policies, privileged service keys leaked to client bundles or unauthenticated routes, mass assignment of privileged columns (`role`, `plan`, `owner`).
- **SSRF & outbound fetches:** Server-side `fetch()` / HTTP calls to user-controlled URLs without scheme/host allowlist or private-IP/metadata (`169.254.169.254`) blocking.
- **Webhook & payment integrity:** Missing cryptographic signature verification (Stripe, GitHub, Resend), missing timestamp/replay window, or non-idempotent webhook handlers.
- **Secret exposure:** Hardcoded keys, tokens in client code, leaked env vars, or raw `.env` reads bypassing the repo's secret manager.
- **Input validation & HTTP guards:** Unsanitized user input, missing type coercion, unchecked bodies, CSRF/CORS misconfiguration (`Access-Control-Allow-Origin: *` with credentials), prototype pollution (`for...in` merges), ReDoS (nested regex quantifiers), loose equality (`==`) on user input, PII/secrets in logs, stack trace leakage to clients.
- *Must pass the 3-point Exploitability Triage Gate in `SKILL.md` before flagging P1/P2.*

### 2. Architecture Reviewer
- **Pattern consistency:** Follows existing codebase patterns and import conventions?
- **Separation of concerns:** Business logic in the right layer?
- **DRY & coupling:** Duplicated logic that should be extracted, or tight coupling where loose coupling is needed?

### 3. Code Quality Reviewer
- **Error handling & edge cases:** Errors caught, logged, returned with proper status codes; null/undefined, empty collections, missing fields handled.
- **Readability & dead code:** Clear consistent naming, shallow nesting/single-purpose functions, no unused imports, dead branches, or commented-out code.

### 4. Performance Reviewer
- **Queries & payloads:** N+1 DB queries in loops, missing indexes on new `WHERE`/`JOIN` columns, oversized API responses.
- **Frontend/bundle:** Large imports that should be dynamic, missing memoization causing unnecessary re-renders.

### 5. Accessibility & i18n Reviewer
- **a11y:** Missing ARIA labels, keyboard-inaccessible elements, missing alt text.
- **i18n & locales:** Hardcoded UI strings that bypass translation utilities; all configured locales handled.

---

## Multi-Perspective Deep Dive & Scenario Exploration

Before final triage, stress-test non-trivial changes across these perspectives and failure scenarios:

| Perspective | What to Evaluate |
|---|---|
| **Developer** | Maintainable? Clear to a new contributor? |
| **Operations** | Production failure modes, logging, monitoring, error recovery? |
| **End User** | Correct flows, edge cases, loading states, error messages? |
| **Security** | Exploitability and compromise blast radius? |
| **Business** | Delivers intended value without unintended side effects? |

**Scenarios to check:**
- **Happy path** & **invalid input** (bad data, malformed types)
- **Boundary conditions** (empty lists, max values, zero, negatives)
- **Concurrent access** (race conditions, duplicate submissions)
- **Scale (10x load)**, **network failures** (external service down), and **partial failures** (step 2 of 3 fails)

---

## Code Review Report Template

```markdown
## Code Review Report

### Summary
- **Models used:** Primary (<model>) + External (<cross-family model or "none — single-family">)
- **Files reviewed:** N
- **Findings:** N P1, N P2, N P3 (N consensus, N solo)
- **Verdict:** APPROVE / REQUEST CHANGES / APPROVE WITH NOTES

---

### P1 — Critical (Blocks Merge)

#### [Finding Title]
- **Dimension:** Security / Architecture / Quality / Performance / A11y
- **File:** `path/to/file.ts:line`
- **Found by:** [Claude + Codex] or [SOLO: ModelName]
- **Issue:** What's wrong and why it matters
- **Fix:** Specific suggestion

---

### P2 — Important (Should Fix)
...

### P3 — Nice-to-Have (Optional)
...

### What Looks Good
(Acknowledge well-written code)

### Model Disagreements

| Finding | Primary | External | Assessment |
|---|---|---|---|
| ... | found | missed | Confirmed / Check / Likely FP |

### Consensus Findings
N findings confirmed by both sides (high confidence).

### Scenarios Tested
(List tested scenarios and outcomes)
```

---

## Review Guidelines & Troubleshooting

- **Positive habits:** Review code as written (prefer targeted fixes over unsolicited rewrites); check overall design as well as line-level bugs; note pre-existing issues as out-of-scope follow-ups rather than blocking findings; prioritize P1/P2 substance over formatting nits.
- **No changes to review:** Verify changes aren't on another branch or only untracked before concluding empty diff.
- **Too many findings:** Detail all P1/P2 issues and summarize P3 count unless asked to list every P3.
