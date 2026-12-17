# Learn — Solution Document Template & Categories

## Categories (`docs/solutions/<category>/`)
- `architecture/` — design pattern decisions
- `build-errors/` — build and compilation fixes
- `database-issues/` — migration, query, schema fixes
- `feat/` — feature implementation patterns
- `i18n/` — localization and translation issues
- `integration-issues/` — API, webhook, third-party fixes
- `performance-issues/` — optimization solutions
- `runtime-errors/` — production/dev runtime fixes
- `security-issues/` — vulnerability fixes
- `test-failures/` — test debugging solutions
- `ui-bugs/` — frontend rendering fixes

## Solution Document Schema

```markdown
---
title: "[Solution Title]"
date: YYYY-MM-DD
category: [category]
tags: [tag1, tag2, tag3]
related: [paths to related docs/solutions]
---

# [Solution Title]

## Problem
What went wrong or what needed to be built (include exact error text).

## Symptoms
How the problem manifested.

## Root Cause
Underlying mechanism, not just the surface error.

## Solution
Step-by-step fix and concise before/after code snippet.

## Prevention
- [ ] **Deterministic gate possible?** If YES: test/hook path or issue link. If NO: pattern below.
- [ ] Pattern / check to follow

## Related
- Link to related solution / decision
```
