# Mode — Config Schema & Delegation Logging Protocol

## `.claude/llm-mode.json` Schema

```json
{
  "mode": "single",
  "updated_at": "2026-12-17T00:00:00Z",
  "stats": {
    "delegations_total": 0,
    "delegations_failed": 0,
    "last_delegation": null
  }
}
```

## Delegation Logging Protocol

Skills that honor `.claude/llm-mode.json` append one pipe-delimited line to `.claude/delegation.log` and update stats in `.claude/llm-mode.json`:

**On success:**
```bash
echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) | <skill> | ok | <duration>s | <notes>" >> .claude/delegation.log
```
Increment `stats.delegations_total` and update `stats.last_delegation`.

**On failure (fallback triggered):**
```bash
echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) | <skill> | fail | <duration>s | <reason>" >> .claude/delegation.log
```
Increment `stats.delegations_failed`. Rotate or truncate `.claude/delegation.log` if it grows past ~10,000 lines.
