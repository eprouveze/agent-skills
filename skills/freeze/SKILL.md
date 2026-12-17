---
name: freeze
description: "Restrict Edit and Write to one directory for the session. Use on 'freeze', 'restrict edits', 'only edit this folder', 'lock down edits', 'scope edits to'."
allowed-tools: Bash, Read, AskUserQuestion
user-invocable: true
hooks:
  PreToolUse:
    - matcher: "Edit"
      hooks:
        - type: command
          command: "bash ${CLAUDE_SKILL_DIR}/bin/check-freeze.sh"
          statusMessage: "Checking freeze boundary..."
    - matcher: "Write"
      hooks:
        - type: command
          command: "bash ${CLAUDE_SKILL_DIR}/bin/check-freeze.sh"
          statusMessage: "Checking freeze boundary..."
  SessionEnd:
    - matcher: ""
      hooks:
        - type: command
          command: "rm -f ${HOME}/.claude/freeze-dir.txt"
metadata:
  version: "1.0.0"
  author: Emmanuel Prouveze
---

# /freeze — Restrict Edits to a Directory

Activate only when explicitly requested by the user (`"freeze"`, `"restrict edits"`, `"only edit this folder"`, `"lock down edits"`, `"scope edits to"`).

Locks file edits to a single directory for the current session. Any `Edit` or `Write` targeting a path outside the allowed directory is blocked until `/unfreeze` or session end.

## Setup

If the target directory wasn't provided in the prompt, ask the user for the directory path (via `AskUserQuestion` in Claude Code, `ask_question` in Antigravity, or a single plain-text question in Codex).

1. Resolve it to an absolute path:
```bash
FREEZE_DIR=$(cd "<user-provided-path>" 2>/dev/null && pwd)
echo "$FREEZE_DIR"
```

2. Append a trailing slash and save the boundary file:
```bash
mkdir -p "$HOME/.claude"
FREEZE_DIR="${FREEZE_DIR%/}/"
echo "$FREEZE_DIR" > "$HOME/.claude/freeze-dir.txt"
echo "Freeze boundary set: $FREEZE_DIR"
```

Confirm to the user: `Edits are now restricted to <path>/. Any Edit or Write outside this directory will be blocked. Run /unfreeze or end the session to lift the boundary.`

## Auto-Cleanup & How It Works

- **SessionEnd hook:** Automatically removes `$HOME/.claude/freeze-dir.txt` when a Claude Code session exits.
- **24h stale expiry:** `bin/check-freeze.sh` deletes freeze files older than 24 hours so crashed sessions never lock future work.
- **Check mechanism:** Reads `tool_input.file_path`, resolves relative paths against `$(pwd)`, and emits `{"permissionDecision":"deny",...}` if outside `$FREEZE_DIR`.

## Cross-Harness Notes

- **Claude Code:** Skill YAML `PreToolUse` and `SessionEnd` hooks enforce `bin/check-freeze.sh` automatically on `Edit` and `Write`.
- **Codex / Antigravity (`agy`):** Skill-scoped YAML `hooks:` are Claude-specific — respect `$HOME/.claude/freeze-dir.txt` as a hard pre-edit check before every file write/edit, and remove it via `/unfreeze` when done. Pass `</dev/null` on non-piped `agy -p` calls.

## Gotchas

- **Trailing `/` prevents prefix collisions:** Keeping the trailing slash stops `/repo/src` from accidentally allowing `/repo/src-old`.
- **Not a Bash sandbox:** Freeze guards `Edit`/`Write` tool calls — `Read`, `Glob`, `Grep` remain open, and shell redirects (`sed -i`, `cp`, `mv`) bypass tool hooks unless checked manually.
- **Ensure target directory exists first:** Verify `cd "<path>"` succeeds before writing `$HOME/.claude/freeze-dir.txt` so an empty path doesn't lock everything.
