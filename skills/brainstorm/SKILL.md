---
name: brainstorm
description: "Explore what you want and why, one question at a time, before planning: software or everyday projects (a remodel, a trip). Use on '/brainstorm', 'let's think about', 'explore approaches', 'what should we build', or 'requirements for'."
allowed-tools: Read, Glob, Grep, Bash, Agent, AskUserQuestion, Write
user-invocable: true
effort: medium
metadata:
  version: "1.1.0"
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

Read the user's request, then pick the track, without asking the user:

- **Software project:** any request about building or changing software, even in an empty folder. Use the software track.
- **Everyday project** (home, travel, family, event, purchase, writing), or any other request in a folder with no source code: use the everyday track in every phase below. Speak the user's language, in plain words. Never mention codebases, repositories, scouts, or `/plan`.

If requirements are already clear and specific, say so and do not force brainstorming. Software track: suggest going directly to `/plan`. Everyday track: offer to start on the first concrete step.

### Phase 2: Lightweight Research

**Everyday track:** read only the files in the current folder that matter to this project (`AGENTS.md`, past decisions, notes, quotes, plans, photos). If there are none, or if you cannot read files, skip this phase and go straight to the first question.

**Software track:**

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

**Everyday track:** your first reply is one short question, nothing else. Ask three to six questions in total (what they want to change, why now, budget, deadline, who else is concerned, what must not change), and stop early once it is clear. Only then propose the 2-3 approaches, and say which one you recommend and why.

### Phase 4: Capture

**Everyday track:** if the folder already has a decisions file (for example `memory/decisions.md` or `memoire/decisions.md`), append the decisions there with the date. Otherwise offer to save a short `brainstorm-<topic>.md` in the project folder. Keep four headings, in the user's language: what we are doing, why this approach, decisions, open questions. If you cannot write files, give the summary in the chat.

**Software track:** write the brainstorm document to `docs/brainstorms/YYYY-MM-DD-<topic>.md`:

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

**Everyday track:** name the single next step (for example, "measure the wall and send me the numbers"), then stop.

**Software track:** present next steps:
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
- **Developer talk on an everyday project:** someone remodeling a kitchen has no codebase and no `/plan`.
- **Paraphrasing decisions:** Reference the brainstorm file directly instead of re-summarizing.
- **Leaving open questions unresolved:** Flag them explicitly — they block planning.

## Gotchas

- Wait for user answers one question at a time (`AskUserQuestion` in Claude Code, `ask_question` in Antigravity, plain concise question in Codex) instead of dumping a multi-part questionnaire.
- Always pass `</dev/null` when invoking `agy -p` non-interactively so it never hangs waiting on stdin.
