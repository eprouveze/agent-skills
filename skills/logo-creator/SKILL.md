---
name: logo-creator
description: "Design logos as editable SVG (Gemini) or raster (OpenAI gpt-image) with interactive preview and multi-size export. Use on 'create a logo', 'design a logo', 'make me a logo', or '/logo-creator'."
allowed-tools: Bash, Read, Write, Edit, Glob, Grep, WebFetch
user-invocable: true
metadata:
  version: "1.1.0"
  author: Emmanuel Prouveze
  argument-hint: "[svg|ai|export]"
---

# Logo Creator

Design brand logos via **SVG** (editable vector via Google Gemini or inline code) and/or **AI Raster** (OpenAI `gpt-image-*`), with a side-by-side HTML light/dark preview and multi-size favicon/PWA export. Works across Claude Code, Codex CLI, and Antigravity (`agy </dev/null`).

## Route by Argument

- `/logo-creator` -> Phase 1 (Interview)
- `/logo-creator svg` -> Phase 2A (SVG concepts)
- `/logo-creator ai` -> Phase 2B (AI raster concepts)
- `/logo-creator export` -> Phase 4 (Export platform sizes)

## Authentication

Reads API keys from shell environment variables first, then `~/.config/agent-skills/image.env` (`chmod 600`):
- **SVG (Gemini):** `GEMINI_API_KEY` or `GOOGLE_AI_API_KEY`
- **AI Raster (OpenAI):** `OPENAI_API_KEY`

Never read or store keys in committed `.env` files. If unset, ask the user to export them or configure `~/.config/agent-skills/image.env`.

## Phase 1: Context & Interview

1. If inside a project directory, read `README*`, `package.json`, and existing stylesheets/design tokens to summarize project name, purpose, and palette first.
2. Ask the user (skipping already-answered items) for:
   - **Method:** Both SVG + AI (recommended), SVG only, or AI raster only
   - **Style:** Minimal/geometric, Bold/premium, Playful/friendly, or Abstract/artistic
   - **Colors:** Project design-system palette, custom hex codes, or open suggestion
   - **Format:** Icon only (square `512x512`), Wordmark only (`1024x512`), or Combination mark

## Phase 2A: SVG Generation

Primary model: `gemini-4-neon` (or current Gemini flagship model from provider docs / workspace model scan). Check `references/prompt-and-script-templates.md` for the prompt structure and runner snippet.

1. Create `logos/concepts/` and generate 3–5 self-contained SVGs (`viewBox="0 0 512 512"` for icons, `0 0 1024 512` for wordmarks; no external fonts or dependencies; legible down to 16–32 px).
2. Fall back to coding SVG concepts directly if no Gemini API key is configured (note lower geometric polish than Gemini SVGs).
3. Render `logos/preview.html` using [references/preview-template.md](references/preview-template.md) and include 64 px / 32 px / 16 px favicon checks during iteration (`logos/iterations/iteration-N.svg`).

## Phase 2B: AI Image Generation

Use OpenAI `gpt-image-2.6-sunburst` (or `gpt-image-2`) via the sibling `image` skill (`../image/scripts/generate.py`) or the TypeScript helper in [references/prompt-and-script-templates.md](references/prompt-and-script-templates.md).

1. Generate 3–4 variations into `logos/concepts/ai-concept-N.png` (`1024x1024`, transparent background, crisp edges, purely visual mark unless wordmark requested).
2. Log every prompt and model ID in `logos/prompts.md` for reproducibility.
3. Render `logos/preview.html` (combined "SVG Concepts" + "AI Concepts" sections when running both) and open it safely with an OS guard (`open` on macOS, `xdg-open` when a display is present, else print the file path).

## Phase 4: Export All Sizes

Write finalized assets to `logos/export/` (`logo.svg`, `logo.png`, `logo-{16,32,48,180,192,512,1024,2048}.png`, and `favicon.ico`).

Detect available image tools with explicit OS guards before resizing:

```bash
# SVG -> PNGs: prefer rsvg-convert, inkscape, magick, or npx sharp-cli
# Raster PNG -> PNGs:
if [ "$(uname -s)" = "Darwin" ] && command -v sips >/dev/null 2>&1; then
  sips -z 512 512 logos/export/logo.png --out logos/export/logo-512.png
elif command -v magick >/dev/null 2>&1; then
  magick logos/export/logo.png -resize 512x512 logos/export/logo-512.png
elif command -v convert >/dev/null 2>&1; then
  convert logos/export/logo.png -resize 512x512 logos/export/logo-512.png
fi
# Optional favicon.ico from 48px PNG when ImageMagick is installed:
# magick logos/export/logo-48.png logos/export/favicon.ico
```

## Gotchas

- **Test at 16 px before finalizing:** Fine inner strokes and thin gradients turn into mud at favicon size; check the 16/32/64 px strip in `logos/preview.html`.
- **`sips` is macOS-only:** Always check `uname -s == Darwin` and fall back to `magick`/`convert`, `rsvg-convert`, or `sharp-cli` on Linux or headless CI.
- **Keep SVGs self-contained:** External `<image>` links or web fonts break when exported to PNG or used as `<img>` favicons.
- **Metered image generation cost:** Confirm with the user before generating large batches of raster concepts.
