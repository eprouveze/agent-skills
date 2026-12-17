---
name: deep-research
description: "Run Perplexity Deep Research via Playwright browser automation (Pro subscription) or Agent API. Trigger on 'deep research', 'research this thoroughly', 'I need a deep dive on', or 'use perplexity to research'."
allowed-tools: Bash, Read, Write
user-invocable: true
metadata:
  version: "1.1.0"
  author: Emmanuel Prouveze
  argument-hint: "<research question>"
---

# Perplexity Deep Research

Run multi-source Perplexity Deep Research reports through Playwright browser automation (using your active Perplexity Pro web subscription at `$0` marginal cost per query) or via the paid Perplexity Agent API for headless pipelines. Works across Claude Code, Codex CLI, and Antigravity (`agy </dev/null`).

## Interactive Web UI vs. Programmatic Agent API

- **Web UI (default for interactive research):** Uses your active Perplexity Pro subscription via a Playwright MCP server (rate-limited, no per-call API fee).
- **Agent API (headless / batch pipelines):** Scriptable HTTP API returning structured JSON and `usage.cost.total_cost` (metered per query):

```bash
[ -f ~/.config/agent-skills/deep-research.env ] && { set -a; . ~/.config/agent-skills/deep-research.env; set +a; }
curl -sS -X POST https://api.perplexity.ai/v1/agent \
  -H "Authorization: Bearer $PERPLEXITY_API_KEY" -H "Content-Type: application/json" \
  -d '{"model":"perplexity/sonar","input":"<research question>","tools":[{"type":"web_search"}],"reasoning":{"effort":"high"}}'
```

## Browser Setup

Use any Playwright MCP server available in your harness:
1. **Persistent headless Playwright MCP** (preferred once logged in, cookies stored in your configured browser profile such as `~/.config/agent-skills/perplexity-profile`).
2. **Headed Playwright MCP** for first-time sign-in or when session cookies expire.

## Execution Flow

1. **Navigate & verify session:** Open `https://www.perplexity.ai` and take a snapshot. If a sign-in prompt is shown instead of an account avatar, pause and ask the user to log in via the headed browser.
2. **Activate Deep Research mode:** Click the search input (`#ask-input` or active textbox), type `/` slowly to open the mode menu, and select **Deep research**.
3. **Enter & submit query:** Type the full research question and press Enter or click Submit.
4. **Poll until completion:** Deep Research typically takes 30–180 seconds ("Searching..." -> "Reading sources..." -> "Analyzing..." -> "Writing report..."). Wait 15s initially, then snapshot every 15–20s (up to 5 minutes) until streaming ends and the **Copy** / **Share** controls appear.
5. **Extract clean Markdown:**
   - **Preferred — Copy button:** Click the report's **Copy** button to place full Markdown (tables, headings, and links intact) onto the clipboard, then read it via `navigator.clipboard.readText()` (granting `clipboard-read` permission in Playwright) or OS clipboard helper:
     ```bash
     if [ "$(uname -s)" = "Darwin" ] && command -v pbpaste >/dev/null 2>&1; then
       pbpaste
     elif [ -n "${WAYLAND_DISPLAY:-}" ] && command -v wl-paste >/dev/null 2>&1; then
       wl-paste
     elif command -v xclip >/dev/null 2>&1; then
       xclip -o -selection clipboard
     fi
     ```
     If running inside a plain browser extension without clipboard access, ask the user to click **Copy** and paste the report rather than slicing truncated `innerText`.
   - **Fallback:** Evaluate DOM extraction on the final `[class*="prose"], [class*="markdown"], article` element (`innerText`), or parse the Playwright accessibility snapshot if DOM selectors fail.
   - Verify the tail words of the report match the page before saving.
6. **Save result:** Write to `docs/research/perplexity-deep-research-YYYY-MM-DD-<slug>.md` (or the caller-requested path) with YAML frontmatter (`source`, `query`, `date`).
7. **Batch queries:** Start each follow-up with the **New thread** control (`Cmd+K` / `Ctrl+K`) instead of reloading `perplexity.ai`, then re-select **Deep research**.

## Example Queries

```text
/deep-research Compare open-source vector databases (Qdrant, Milvus, pgvector, Chroma) on hybrid search benchmarks, licensing, and managed cloud pricing.
/deep-research Analyze the developer CLI packaging ecosystem across Homebrew, npm, uv, and cargo — distribution trade-offs and signing requirements.
```

## Gotchas

- **Deep Research mode resets on every navigation:** Always re-enable Deep Research via `/` before submitting a new query.
- **Avoid `innerText` when Copy works:** `innerText` flattens Markdown tables and strips source links; always prefer the report's **Copy** button + `clipboard-read` / OS pasteboard.
- **Respect Pro rate limits in batches:** Pause ~60 seconds between queries if Perplexity throttles consecutive Deep Research runs.
- **Verify clipboard completeness:** Check the first and last paragraphs against the browser view so an incomplete clipboard write is caught immediately.
