# Pair Session — Reference Templates & Turn Examples

## 1. Advisor Prompt Template

```text
You are reviewing code proposed by another AI (Primary Builder).
Find real bugs, regressions, edge cases, and convention violations.

## Project Context (Layer 1)
<compact preamble from brand.json, project-intel.md, failure-atlas.md>

## This Turn's Context (Layer 2)
<20-30 lines of existing surrounding code + callers>

TASK: <task description>
PROPOSED APPROACH: <builder summary>
CODE CHANGES:
<unified diff or targeted excerpt>

Respond with ONE of:
1. APPROVE — changes look good (+ optional minor suggestions)
2. CONCERNS — concrete issues to address (list with file/symbol)
3. ALTERNATIVE — better approach with rationale
4. QUESTION — specific clarification needed before reviewing
```

## 2. Ping-Pong TDD Turn Cycle (`--style ping-pong`)

1. **Builder writes failing test (RED)** -> runs test command (`FAIL`).
2. **Advisor reviews test design** + proposes minimal implementation approach.
3. **Builder implements minimal code (GREEN)** -> runs tests (`PASS`).
4. **Advisor reviews accumulated code** -> Builder refactors if needed.

## 3. Strong-Style Pairing (`--style strong`)

1. **Builder requests proposal** for the current task.
2. **Advisor proposes architecture + concise pseudocode** (<=200 lines).
3. **Builder implements as proposed**, surfacing clarifying questions inline before deviating.
4. **Advisor verifies implementation** against intent and edge cases.

## 4. Disagreement & Session Log Templates

```text
### DISAGREEMENT LOGGED
Advisor suggested: <suggestion>
Builder decision: <decision>
Reasoning: <concrete rationale>
```

Session completion file (`pair-sessions/YYYY-MM-DD-<slug>.md`):

```markdown
---
date: YYYY-MM-DD
session_id: <id>
task: <description>
style: standard|ping-pong|strong
turns: <count>
outcome: completed|paused|redirected
---

# Pair Session: <task>

## Summary
## Key Decisions
## Advisor Contributions
## Knowledge Transferred
- **[pattern|gotcha|technique|convention|tool]** <insight>
```
