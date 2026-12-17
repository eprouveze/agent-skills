# Second Opinion — Lanes, Modes & Troubleshooting

## Model Tier Matrix

| Stakes / Mode | Primary CLI Lane | Alternate / Fallback | Notes |
|---|---|---|---|
| Review, low stakes | Codex (`gpt-6.2-sol` / `gpt-5.5` medium) | `agy` (Gemini) / Kimi / DeepSeek | Fast, lower token budget for small non-critical diffs |
| Review, high stakes | Codex (`gpt-6.3-astra` / `gpt-5.5`, `xhigh`) | `agy` (Gemini Pro/Neon) -> Kimi -> DeepSeek | Auth, secrets, billing, migrations, infra, hooks |
| Challenge / Consult | Codex (`xhigh` reasoning, `-s read-only`) | `agy` (Gemini Pro/Neon) | Multi-turn context persisted in `.context/second-opinion-consult.md` |

## Auth & Headless Quirks

- **Codex CLI:** Verify `"auth_mode": "chatgpt"` in `~/.codex/auth.json`. If missing or expired, tell the user to run `codex login` interactively.
- **Antigravity CLI (`agy`):**
  - Ensure standalone `~/.local/bin/agy` precedes `/opt/homebrew/bin/agy` on PATH if the desktop app is installed.
  - Always pass `</dev/null` and run inside a clean temp directory (`mktemp -d`) so `agy` never hangs on TTY reads or attempts local repo tool calls during a pure diff review.
  - Set generous wrapper timeouts (e.g. `300s–900s`) for large diffs.

## Output Parsing (Codex JSONL)

Extract `agent_message` safely from `codex exec --json` output:
```bash
python3 -c '
import json, sys
for line in sys.stdin:
    try:
        ev = json.loads(line)
        if "agent_message" in ev:
            print(ev["agent_message"])
    except Exception:
        pass
' < /tmp/so-raw.jsonl
```

## Error & Exit Troubleshooting

| Signal | Cause / Action |
|---|---|
| `codex: command not found` | Install via `npm install -g @openai/codex` |
| Auth failure / token expired | User runs `codex login` interactively |
| `rc=0` with empty stdout | Quota/credits exhausted or CLI timed out; inspect stderr and switch to alternate cross-family lane (`agy`) |
| Diff too large / timeout (`300s`) | Slice by directory with `SCOPE="<path>"` or review against `HEAD~1` |
| Stale session resume | Delete `.context/second-opinion-consult.md` / `.context/codex-session-id` and start fresh |
