# Skill Classification & Optional Evals Spec

## Visibility Classification (`generic` / `personal` / `meta`)

Applied **in order** — first hit wins. `/skill-audit` proposes `metadata.visibility` in reports without auto-writing it:

### P1–P5 (Hard Veto -> `personal`)
- **P1:** Private personal name, personal email address, or non-public contact PII in body prose.
- **P2:** Proprietary brand, client, or unreleased stealth product names.
- **P3:** Machine-specific absolute paths (`$HOME/<username>` or literal home-dir paths, private repo checkouts, internal hostnames/IPs).
- **P4:** Content generated in a specific real person's private voice/identity profile.
- **P5:** Stealth or confidential business-routing machinery.

### M1–M2 (Else -> `meta`)
- **M1:** Skill governs how the agent harness itself operates (session mechanics, model routing, memory consolidation, work tracking) rather than an external deliverable.
- **M2:** Skill maintains the skill suite's own tooling, schemas, or automation (`skill-creator`, `skill-audit`).

### Default -> `generic`
Applies when neither P1–P5 nor M1–M2 match.

---

## `repo_ready` 8-Point Public Release Checklist

Only applies when `visibility: generic`. All 8 checks must pass:

1. No hardcoded machine-specific paths outside portable conventions (`~/`, relative paths).
2. No embedded API-key patterns or private credential pointers.
3. No references to personal domains, registrars, or private accounts — even in examples.
4. Standalone-readable without assuming private orchestration files (`CLAUDE.md` / custom boards).
5. All helper scripts/assets are bundled inside `scripts/` or `references/` (or external dependencies are explicitly documented).
6. Upstream open-source license and attribution are preserved when code is derived externally.
7. No real customer or confidential business data in examples/fixtures.
8. Private local author aliases stripped or replaced with proper public attribution.

---

## Optional `evals/cases.md` Regression Format

High-stakes skills or skills with strict guards may ship a sibling `evals/cases.md` with **3 to 5** input -> expected-output pairs:

```markdown
# <skill-name> — eval cases

Defines "good" for this skill: N input -> expected-output pairs for regression checks.

## Case 1: <short label>

**Input:**
<a realistic user message or trigger phrase>

**Expected:**
- <concrete, checkable behavior or output>
- <what it should NOT do, if relevant>
```

Rules:
- Keep **3 to 5 cases** per file.
- Ground every case in the skill's own `SKILL.md` triggers and rules.
- Write checkable true/false expectations (never vague placeholders like "does a good job").
- Include at least one edge or negative ("when NOT to use" / guard block) case.
