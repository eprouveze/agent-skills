# Codex Write — Prompt Template, Verification & Report

## Prompt Structure

```text
You are working on a [FRAMEWORK] application.

## Project Context
[FROM .claude/brand.json OR REPO INSPECTION]

## Conventions
[CONVENTIONS FROM brand.json, CLAUDE.md, OR EXISTING CODE]

## Terminology
[USE / AVOID TERMS IF APPLICABLE]

## Known Mistakes — DO NOT REPEAT
[MATCHING PREVENTION RULES FROM failure-atlas.md, IF ANY]

## Task
[SPECIFIC TASK DESCRIPTION]

## Files to Modify/Create
[EXACT FILE PATHS AND RESPONSIBILITIES]

## Existing Code Reference
[PASTE CONCRETE SIMILAR FILE / TYPES TO IMITATE]
```

## 4-Layer Verification Pipeline

1. **Exit code:** Non-zero exit triggers fallback.
2. **Diff review:**
   ```bash
   git diff --stat
   git diff
   ```
   Check for expected files only, clean scope, and zero stray temp files.
3. **Type-check & tests:**
   ```bash
   npm run type-check 2>&1 | tail -20   # or project test/lint command
   ```
4. **Convention & security review:** Read every changed hunk before reporting success; fix minor issues surgically in place.

## Fallback Cascade

Trigger fallback when: exit code != 0, empty diff, diff touches >3x expected files, >10 new type errors, or security defects appear.

```bash
git checkout -- .
git clean -fd
```
Inform the user (`"Codex delegation did not produce usable output; implementing directly."`) and complete the task locally.

## Post-Execution Report

Optional local delegation log (`.claude/delegation.log`):
`YYYY-MM-DDTHH:MM:SSZ | codex-write | ok | Ns | <short task description>`

Report format:

```markdown
## Codex Delegation: [Task]

### Result: [Success / Partial (fixed N issues) / Fallback (written directly)]

### Files Changed
- `path/to/file` — [what changed]

### Verification
- Type check / tests: [pass / N issues fixed]
- Convention review: [pass / N issues fixed]
```
