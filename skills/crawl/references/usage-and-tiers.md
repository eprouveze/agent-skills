# Crawl — Setup, Options & Output Schema

## Cloudflare Browser Rendering Setup (Optional)

If `CLOUDFLARE_ACCOUNT_ID` and `CLOUDFLARE_BR_TOKEN` are unset, Cloudflare is skipped automatically and `crawl.ts` operates in direct-fetch-only mode.

1. Find your **Account ID** on the Cloudflare Dashboard (`https://dash.cloudflare.com`).
2. Create an API token (`https://dash.cloudflare.com/profile/api-tokens`) with **Account -> Browser Rendering -> Edit** permission.
3. Run interactive setup (writes `~/.config/claude-skills/crawl.env` with mode `600`, auto-loaded ahead of `~/.env`):
   ```bash
   npx tsx scripts/crawl.ts --setup
   ```
   Or export variables directly:
   ```bash
   export CLOUDFLARE_ACCOUNT_ID="your-account-id"
   export CLOUDFLARE_BR_TOKEN="your-api-token"
   ```

## CLI Flags

| Flag | Values | Default | Notes |
|---|---|---|---|
| `--format` | `markdown` \| `html` | `markdown` | Output format |
| `--tier` | `all` \| `cf` \| `direct` | `all` | Tier order to attempt |
| `--save` | `<path>` | — | File path (single) or output dir (`--batch`) |
| `--batch` | `<file>` | — | One URL per line (`#` comments ignored) |
| `--json` | flag | off | Emit JSON `CrawlResult` instead of raw text |
| `--summarize` | flag | off | Optional 2–3 sentence summary (uses `GEMINI_API_KEY` or `GOOGLE_AI_API_KEY` if set) |

## TypeScript Import

```typescript
import { crawl } from "./scripts/crawl.ts";

const result = await crawl("https://example.com", { format: "markdown" });
if (result.content && !result.error) {
  // result.content holds markdown
} else {
  // inspect result.error and result.blocked
}
```

## Saved Frontmatter & Exit Codes

`--save` prepends YAML metadata:
```yaml
---
url: https://example.com
tier: cf-markdown
fetched_at: 2026-06-06T12:00:00.000Z
content_length: 4821
http_status: 200
---
```
- **Exit codes:** `0` = success, `1` = all tiers failed (`blocked: true` indicates WAF/CAPTCHA), `2` = invalid arguments.
