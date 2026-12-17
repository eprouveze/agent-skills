---
name: k3
description: "Get a fast second opinion from Kimi K3 (Moonshot) via Kimi CLI or Moonshot API on questions, plans, or diffs. Use on '/k3', 'ask kimi', 'what does K3 think', or 'kimi second opinion'."
allowed-tools: Bash, Read
user-invocable: true
metadata:
  version: "1.1.0"
  author: Emmanuel Prouveze
  argument-hint: "<promptfile> [repo-dir]"
---

# /k3 — Kimi K3 Second Opinion

Obtain an independent cross-model review from Kimi K3 (`kimi-k3.1-pro`) via `scripts/k3.sh`. Works across Claude Code, Codex CLI, and Antigravity (`agy </dev/null`).

## Setup & Authentication

`scripts/k3.sh` routes in order:
1. Optional flat-rate CLI wrapper if `KIMI_CODING_CMD` is configured (unless `K3_ALLOW_PREPAID=1`).
2. Agentic `kimi` CLI (`~/.kimi-code/bin/kimi` or on `PATH`), which inspects repo files directly when `[repo-dir]` is passed.
3. Moonshot Chat Completions API (`https://api.moonshot.ai/v1/chat/completions`) using `KIMI_API_KEY` from environment variables or `~/.config/agent-skills/k3.env` (`chmod 600`).

See [references/prepaid-setup.md](references/prepaid-setup.md) for CLI and API configuration, or run:

```bash
bash scripts/k3.sh --setup
```

## Protocol

1. **Assemble the prompt** in a temporary file (`git diff` `<= 400` lines, plan excerpt, or error + suspect code).
2. **Run the wrapper** (avoid hand-rolled `curl` so Moonshot parameter quirks are handled cleanly):
   ```bash
   bash scripts/k3.sh <promptfile> [repo-dir]
   ```
   When passing `[repo-dir]`, launch in the background or with a generous timeout because tool-assisted exploration and K3 reasoning can exceed short foreground timeouts.
3. **Deliver a structured comparison, not a raw relay:**
   - **(a)** K3's position in 2–4 sentences
   - **(b)** Where it agrees or disagrees with your own analysis
   - **(c)** Your final recommendation and the concrete check/evidence that settles any dispute.

## Gotchas

- **Never send `temperature` to the Moonshot API:** `kimi-k3.1-pro` server-fixes `temperature=1` and rejects any explicit `temperature` field with HTTP 400. `scripts/k3.sh` omits it intentionally.
- **Allow long timeouts on design reviews:** K3 reasoning generations routinely run >300s; `scripts/k3.sh` uses a 1500s HTTP timeout for the API fallback.
- **Do not spend prepaid API credits silently:** If you rely on a flat-rate subscription CLI (`KIMI_CODING_CMD`), report a missing/exhausted wrapper instead of switching to metered API calls without user approval.
- **Verify factual claims independently:** K3 is thorough on code/design flaws, but always check file paths, symbols, and external model/library claims against primary sources.
