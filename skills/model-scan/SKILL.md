---
name: model-scan
description: "Scan LLM, image, and video provider APIs for current models, specs, pricing, and deprecations. Use on 'scan models', 'refresh models', 'what models are available', or 'model pricing'."
allowed-tools: Bash, Read, Edit, Glob, Grep, WebFetch, WebSearch
user-invocable: true
effort: medium
metadata:
  author: Emmanuel Prouveze
  version: "0.2.0"
  last-updated: "2026-12-17"
  last-consolidated: "2026-12-17"
---

# /model-scan — Provider Model & Pricing Scanner

Query LLM provider APIs, snapshot official documentation for specs and deprecations, and produce a structured report (`docs/briefings/model-scan/YYYY-MM-DD.json`) using `scripts/model-scan.ts`.

## Two Jobs, Two Rules

1. **Model STATE (automatic):** Which models exist, context windows, capabilities, pricing, and deprecations. Write JSON and doc snapshots automatically without a dry-run ceremony.
2. **Model SELECTION (approval-gated):** Changing the curated `"Current AI Model IDs"` table in `CLAUDE.md` (or swapping production model slots) **requires explicit user approval** — show an ID-keyed diff (`ADDED` / `CHANGED` / `REMOVED`) and wait for approval before modifying production routing.

## Route by Argument

- `model-scan` -> Run scanner (`npx tsx scripts/model-scan.ts --update-claude-md`), report deltas/deprecations, and fill TBDs.
- `model-scan list` -> Scan and display results without touching `CLAUDE.md`.
- `model-scan fast` -> Reuse cached doc snapshots (`--skip-docs`) while updating output.

```bash
cd "$(git rev-parse --show-toplevel)" && npx tsx scripts/model-scan.ts --setup   # verify keys first
cd "$(git rev-parse --show-toplevel)" && npx tsx scripts/model-scan.ts --update-claude-md
```

## Phase 1: Scan & Graceful Degradation

`scripts/model-scan.ts` reads env vars (`OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GEMINI_API_KEY` — extendable to Moonshot, DeepSeek, Perplexity, xAI, MiniMax, z.ai) and fetches official model/pricing pages to `docs/briefings/model-scan/docs/YYYY-MM-DD/*.txt`.

- **Per-provider failure isolation:** Missing keys or 401/403/network errors skip only that provider and surface it clearly — never abort the entire scan or misreport failed provider IDs as "retired".
- **Deprecation cross-check:** Inspect deprecation snapshots and highlight:
  - Curated models marked `deprecated` or `retired` (**BLOCK** — replace before shutdown)
  - Shutdown dates `< 90` days away (**WARN**)
  - `preview` models (**NOTE** — short shutdown notice windows)
  - Cross-check any changed model IDs against active failover/routing files in your codebase.

## Phase 2: Fill TBDs & Frontier Discovery

Providers often hide pricing or context limits behind JS-rendered pages:
1. Check Context7 (if available) or `WebSearch` + `WebFetch` (or `/crawl`) for missing specs and deprecation dates.
2. Optionally check recent benchmark/leaderboard releases (`WebSearch` for new frontier launches) and surface unkeyed top models as candidates.
3. Update `FALLBACK_PRICING` in `scripts/model-scan.ts` with verified specs (keep Codex variants like `gpt-5.3-codex` separate from base models — they differ in pricing and behavior) and re-run.

## Guardrails & Anti-Patterns

- **One slug = one model version:** Track explicit versioned IDs rather than mutable aliases.
- **Replace renamed tiers, don't duplicate:** When a provider renames tier patterns, replace the legacy slot rule instead of leaving both old and new rows active.
- **Never swap across model modalities:** Only replace an image or transcription model with one that explicitly supports `image_generation` or transcription (never an LLM-only ID).
- **Staleness rule:** If the latest scan JSON in `docs/briefings/model-scan/` is `> 7` days old, re-run `/model-scan` before pinning new model IDs.
- **CLI extras vs API:** Subscription CLIs (`claude`, `codex`, `agy` — replacing sunset Gemini CLI on consumer plans; pass `</dev/null` on headless `agy -p` calls) are tracked in `CLI_EXTRAS` inside `scripts/model-scan.ts` since they don't expose `/models` APIs.
