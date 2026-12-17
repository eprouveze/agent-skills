---
name: unfreeze
description: "Remove the directory edit restriction set by /freeze so edits are unrestricted again. Use when asked to 'unfreeze', 'unlock edits', or 'remove edit restriction'."
allowed-tools: Bash
user-invocable: true
metadata:
  version: "1.0.0"
  author: Emmanuel Prouveze
---

# /unfreeze — Remove Edit Restrictions

Activate when explicitly asked to remove a `/freeze` edit restriction (`"unfreeze"`, `"unlock edits"`, `"remove edit restriction"`).

Removes the session freeze boundary file so edits across all project directories work normally again:

```bash
rm -f "$HOME/.claude/freeze-dir.txt"
echo "Freeze boundary removed. Edits are now unrestricted."
```

## Cross-Harness Notes

- **Claude Code / Codex / Antigravity (`agy`):** Removing `$HOME/.claude/freeze-dir.txt` immediately clears the boundary across all harnesses. Pass `</dev/null` on non-piped `agy -p` calls.

## Gotchas

- **Scope is `/freeze` only:** Running `/unfreeze` clears directory restrictions; it does not disable `/careful` Bash hooks or revert any files already modified.
