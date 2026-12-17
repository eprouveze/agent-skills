---
name: brainstorm
description: "Explore requirements and approaches (WHAT and WHY, not HOW) before planning. Use on '/brainstorm', 'let's think about', 'explore approaches', 'what should we build', or 'requirements for'."
allowed-tools: Read, Glob, Grep, Bash, Agent, AskUserQuestion, Write
user-invocable: true
effort: medium
metadata:
  version: "1.0.0"
  author: Emmanuel Prouveze
---

# Brainstorm — Explore Before You Plan

Answers the WHAT and WHY before `/plan` answers the HOW. Prevents wasted planning on unclear requirements.

## When to Use

- Requirements are vague or ambiguous
- Multiple valid approaches exist
- Scope needs narrowing
- User says "let's think about", "explore", "brainstorm"

Do NOT use when:
- Requirements are already clear and specific
- User just wants implementation (use `/plan` or implement directly)

## Immediate Action

### Phase 1: Assess Clarity

Read the user's request. If requirements are already clear and specific, say so and suggest going directly to `/plan`. Do not force brainstorming when it is not needed.

### Phase 2: Lightweight Research

Launch 2 parallel read-only scouts (in Claude Code: fast `Agent`; in Antigravity: `research` subagent or `agy -p "<prompt>" </dev/null`; in Codex: concise inline repo scan):

**Scout A: Codebase Patterns**
- Search for existing patterns related to the request
- Check `CLAUDE.md` / `AGENTS.md` for relevant constraints
- Find similar implementations in the codebase

**Scout B: Past Solutions**
- Search `docs/solutions/` for related work
- Check `docs/decisions/log.md` for prior decisions on this topic
- Surface any relevant learnings

### Phase 3: Collaborative Exploration

Ask questions **ONE AT A TIME**. Never dump 5 questions at once.

Guidelines:
- Use multiple-choice when natural options exist
- Validate assumptions explicitly ("I'm assuming X — correct?")
- Explore 2-3 concrete approaches with pros/cons
- Lead with your recommendation
- Apply YAGNI — push back on unnecessary complexity
- Track open questions explicitly

### Phase 4: Capture

Write the brainstorm document to `docs/brainstorms/YYYY-MM-DD-<topic>.md`:

```markdown
# Brainstorm: [Topic]

**Date:** YYYY-MM-DD
**Status:** Complete

## What We're Building
[Clear statement of the feature/change]

## Why This Approach
[Rationale for the chosen direction]

## Key Decisions
- [Decision 1]: [choice made] — because [reason]
- [Decision 2]: [choice made] — because [reason]

## Open Questions
- [ ] [Any unresolved questions — MUST be answered before planning]

## Approaches Considered
### Option A: [name] (recommended / rejected)
- Pros: ...
- Cons: ...

### Option B: [name] (recommended / rejected)
- Pros: ...
- Cons: ...

## Next Step
-> /plan [brief description referencing this brainstorm]
```

### Phase 5: Handoff

Present next steps:
1. Review and refine the brainstorm
2. Proceed to `/plan` (which carries forward this brainstorm)
3. Ask more questions
4. Done for now

## Integration with /plan

When `/plan` runs, check for recent brainstorm documents in `docs/brainstorms/` matching the feature description. Carry forward decisions and skip already-answered refinement questions.

## Cross-Harness Notes

- **Claude Code:** Run Phase 2 with parallel `Agent` calls and ask questions one by one with `AskUserQuestion`.
- **Codex:** Run Phase 2 as a concise read-only scan and ask one crisp plain-text question per turn.
- **Antigravity (`agy`):** Use `research` subagent or `agy -p "<prompt>" </dev/null` for Phase 2 and `ask_question` in interactive sessions.

## Anti-Patterns

- **Brainstorming clear requirements:** If the user knows what they want, skip to `/plan`.
- **Asking all questions upfront:** ONE question at a time.
- **Paraphrasing decisions:** Reference the brainstorm file directly instead of re-summarizing.
- **Leaving open questions unresolved:** Flag them explicitly — they block planning.

## Gotchas

- Wait for user answers one question at a time (`AskUserQuestion` in Claude Code, `ask_question` in Antigravity, plain concise question in Codex) instead of dumping a multi-part questionnaire.
- Always pass `</dev/null` when invoking `agy -p` non-interactively so it never hangs waiting on stdin.
