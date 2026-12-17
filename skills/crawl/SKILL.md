---
name: crawl
description: "Fetch web pages (including JS-rendered SPAs or bot-protected URLs) to clean markdown or HTML. Zero-setup direct fetch plus optional Cloudflare Browser Rendering. Use on 'crawl this page', 'fetch this URL', or HTTP 403."
allowed-tools: Bash, Read, Write
user-invocable: true
effort: low
metadata:
  author: Emmanuel Prouveze
  version: "0.2.0"
  last-updated: "2026-12-17"
  last-consolidated: "2026-06-06"
  argument-hint: "<url> [options]"
---

# /crawl — Tiered Web Page Fetcher

Fetch web pages (static HTML, `.md.txt` / `llms.txt`, JS-rendered SPAs, or WAF-protected URLs) into clean markdown or HTML using `scripts/crawl.ts` (`npx tsx`).

Detailed CLI options, TypeScript import examples, Cloudflare setup, and output schema live in [references/usage-and-tiers.md](references/usage-and-tiers.md).

## Tiers

| Tier | Setup | Best For |
|---|---|---|
| **1. Cloudflare Browser Rendering** | Optional `CLOUDFLARE_ACCOUNT_ID` + `CLOUDFLARE_BR_TOKEN` | JS-rendered SPAs, redirects, WAF-protected pages |
| **2. Direct HTTP Fetch** | None (Node + `tsx`) | Static HTML, `.md.txt`, `llms.txt`, raw docs |
| **3. Browser Fallback (optional)** | Local headless browser / Playwright MCP | Read-only `innerText` extraction when both tiers hit JS/bot blocks (never log in or bypass paywalls) |

Under the default `--tier all`, Cloudflare runs first when credentials are set and degrades automatically to direct fetch when unset or blocked.

## Quick Usage

```bash
# Single URL -> markdown to stdout (direct fetch works with zero config)
npx tsx scripts/crawl.ts "https://example.com"

# Save with YAML frontmatter metadata
npx tsx scripts/crawl.ts "https://example.com" --save ./output.md

# Skip Cloudflare for plain-text/llms.txt endpoints, or force Cloudflare
npx tsx scripts/crawl.ts "https://example.com/llms.txt" --tier direct
npx tsx scripts/crawl.ts "https://example.com" --tier cf

# Batch URLs (concurrency-capped) or structured JSON
npx tsx scripts/crawl.ts --batch urls.txt --save ./output/
npx tsx scripts/crawl.ts "https://example.com" --json

# Optional Cloudflare credentials setup -> ~/.config/claude-skills/crawl.env (chmod 600)
npx tsx scripts/crawl.ts --setup
```

## Known Limits & Gotchas

- **Some origins block Cloudflare egress IPs too** (e.g. OpenAI docs return 403 on both tiers) — fall back to GitHub READMEs, official docs APIs, or Context7.
- **Heavy JS SPAs** may return `"Loading..."` if hydration exceeds CF's wait window — inspect output length before trusting it.
- **Respect rate limits:** Use `--batch` (capped at concurrency 5) rather than tight shell loops, and never hardcode tokens inside scripts.
- **Paywalls & CAPTCHAs:** Stop and report when a target requires login or human verification; never attempt automated logins or paywall bypasses.
