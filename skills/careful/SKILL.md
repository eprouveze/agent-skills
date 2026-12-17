---
name: careful
description: "Safety guardrails for destructive commands — warns before rm -rf, DROP TABLE, force-push, git reset --hard, git add -A. Use on 'be careful', 'safety mode', 'prod mode', 'careful mode'."
allowed-tools: Bash, Read
user-invocable: true
hooks:
  PreToolUse:
    - matcher: "Bash"
      hooks:
        - type: command
          command: "bash ${CLAUDE_SKILL_DIR}/bin/check-careful.sh"
          statusMessage: "Checking for destructive commands..."
metadata:
  version: "1.0.0"
  author: Emmanuel Prouveze
---

# /careful — Destructive Command Guardrails

Activate only when explicitly requested by the user (`"be careful"`, `"careful mode"`, `"safety mode"`, `"prod mode"`) — never activate incidentally on unrelated mentions.

When active, destructive Bash commands are intercepted before execution so you can confirm or cancel first.

## Protected Patterns

| Pattern | Example | Risk |
|---|---|---|
| `rm -rf` / `rm -r` / `rm --recursive` | `rm -rf /var/data` | Recursive delete |
| `DROP TABLE` / `DROP DATABASE` / `TRUNCATE` | `DROP TABLE users;` | Permanent SQL data loss |
| `git push --force` / `-f` | `git push -f origin main` | Remote history rewrite |
| `git reset --hard` | `git reset --hard HEAD~3` | Uncommitted work loss |
| `git checkout .` / `git restore .` | `git checkout .` | Uncommitted work loss |
| `git add -A` / `git add .` | `git add -A` | Stages scratch/debug/junk files |
| `nohup` (on managed hosts) | `nohup node bot.js &` | Duplicates systemd-managed daemons |
| `kubectl delete` | `kubectl delete pod` | Production cluster impact |
| `docker rm -f` / `docker system prune` | `docker system prune -a` | Container/image loss |

## Safe Exceptions (No Warning)

- `rm -rf` targeting build/cache directories only (`node_modules`, `.next`, `dist`, `__pycache__`, `.cache`, `build`, `.turbo`, `coverage`)
- `git add -u` (stages tracked files only)

## Additional Staging & Service Guardrails

- **`git add -A` / `git add .`:** Stage files explicitly (`git add <file1> <file2>`) or use `git add -u` so untracked debug scripts and local caches are never swept into a commit.
- **`nohup`:** If a service is managed by `systemd`, restart it via `systemctl restart <service>` instead of spawning a second background daemon with `nohup`.

## Cross-Harness Notes

- **Claude Code:** Uses the YAML `PreToolUse` hook (`bin/check-careful.sh`) to emit `permissionDecision: "ask"` automatically before matching Bash calls.
- **Codex / Antigravity (`agy`):** Skill-scoped YAML `hooks:` are Claude-specific — manually apply the Protected Patterns table above and ask the user before running any destructive command (or test a command string by piping `{"tool_input":{"command":"..."}}` into `bash bin/check-careful.sh`). Pass `</dev/null` on non-piped `agy -p` calls.

## Gotchas

- **Hooks are session-scoped in Claude Code:** End or restart the session to deactivate `/careful`.
- **Safe-exception regex:** Chained commands like `rm -rf dist && rm -rf /tmp/other` match `dist` first if not inspected carefully — still verify full compound Bash lines manually before running.
