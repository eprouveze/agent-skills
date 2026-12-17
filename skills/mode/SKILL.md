---
name: mode
description: "Toggle single-LLM vs multi-LLM (Antigravity, Codex, Perplexity, Kimi, DeepSeek) routing. Use on 'mode', 'switch to multi', 'use gemini', 'delegation status', or 'token savings'."
allowed-tools: Bash, Read, Write
user-invocable: true
effort: low
metadata:
  author: Emmanuel Prouveze
  version: "2.4.0"
  last-updated: "2026-12-17"
  last-consolidated: "2026-06-04"
---

# /mode — LLM Routing Switch

Toggle per-project delegation in `.claude/llm-mode.json` between `single` (native orchestrator only) and `multi` (offload heavy reading, bulk codegen, or research to specialized CLIs/APIs).

JSON config schema and the shared delegation logging protocol live in [references/routing-and-logging.md](references/routing-and-logging.md).

## Delegation Targets

| Role | CLI / API | Notes |
|---|---|---|
| **Heavy reading** | Antigravity CLI (`agy`) | Replaces sunset Gemini CLI on consumer plans; pass `--model <id>` from `agy models` and `</dev/null` on headless `-p` calls |
| **Heavy writing** | Codex CLI (`codex`) | ChatGPT subscription (`~/.codex/auth.json`); high-throughput codegen & diff review |
| **Web search** | Perplexity API (`PERPLEXITY_API_KEY`) | Live docs and breaking changes |
| **Contrarian / fast** | Kimi (`KIMI_API_KEY`) / DeepSeek (`DEEPSEEK_API_KEY`) | Optional OpenAI-compatible endpoints (Kimi requires `temperature: 1`; disable thinking for fast tasks) |

## Route by Argument

- No args -> **Show Status**
- `multi` -> **Switch to Multi**
- `single` -> **Switch to Single**
- `stats` -> **Show Delegation Log** (last 20 entries + failure rate + avg duration)
- `reset` -> **Reset to Defaults** (`mode: "single"`, zeroed stats, clean log)

## Show Status (Default)

Read `.claude/llm-mode.json` (if absent, report `Mode: SINGLE (default — no config file yet)`) and probe installed targets non-destructively:
1. Antigravity: `"$(command -v agy || echo "$HOME/.local/bin/agy")" --version 2>/dev/null` (prefer standalone `~/.local/bin/agy` over `/opt/homebrew/bin/agy` desktop cask shim).
2. Codex: `codex --version 2>/dev/null` + check `"auth_mode": "chatgpt"` in `~/.codex/auth.json`.
3. Optional API keys: check whether `$PERPLEXITY_API_KEY`, `$KIMI_API_KEY`, and `$DEEPSEEK_API_KEY` are set (never print secret values).
4. Delegation log counts from `.claude/delegation.log` (`ok` vs `fail`, failure %, last run).

## Switch to Multi

1. Verify `agy` (or legacy enterprise `gemini`) is installed and authenticated:
   ```bash
   agy --version 2>/dev/null || gemini --version 2>/dev/null
   agy -p "Reply with exactly: OK" </dev/null 2>/dev/null || gemini -p "Reply with exactly: OK" -o text 2>/dev/null
   ```
   If unauthenticated, explain how to install (`curl -fsSL https://antigravity.google/cli/install.sh | bash`) or sign in interactively before switching.
2. Write `"mode": "multi"` and current UTC `updated_at` into `.claude/llm-mode.json`.
3. Append `YYYY-MM-DDTHH:MM:SSZ | mode | ok | 0s | Switched to multi-LLM mode` to `.claude/delegation.log`.
4. Non-blockingly report Codex and optional API key readiness.

## Switch to Single

Set `"mode": "single"` in `.claude/llm-mode.json`, update `updated_at`, append log entry, and confirm native-only execution.

## Gotchas

- **`agy -p` deadlocks without `</dev/null`:** Antigravity CLI waits on TTY stdin if not redirected or piped.
- **Standalone vs desktop `agy`:** Ensure `~/.local/bin/agy` precedes `/opt/homebrew/bin/agy` on PATH.
- **Silent fallback masks broken auth:** Surface failure rate in `mode` status so expired CLI auth doesn't silently burn main-model context.
- **Per-project scope:** `.claude/llm-mode.json` affects only the current repo directory.
