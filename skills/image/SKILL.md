---
name: image
description: "Generate or edit images via OpenAI (gpt-image-2.6-sunburst) or Google Gemini Nano Banana APIs. Use on '/image <prompt>', 'generate an image', 'make a picture of...', or AI asset unstacking."
allowed-tools: Bash, Read, Write
user-invocable: true
metadata:
  version: "1.1.0"
  author: Emmanuel Prouveze
  argument-hint: "<prompt> [--model ...] [--size|--aspect-ratio ...] [--out ...]"
---

# /image — Multi-Provider Image Generation & Asset Kit

Generate or edit images from a text prompt using `scripts/generate.py` (OpenAI `gpt-image-*` and Google `gemini-*` / `imagen-*`) or `scripts/nb3.py` (Nano Banana 3 unstacking, multi-ref, localization, and SVG). Works identically across Claude Code, Codex CLI, and Antigravity (`agy </dev/null`).

## Setup & Authentication

| Variable | Provider | Notes |
|---|---|---|
| `OPENAI_API_KEY` | OpenAI | Used for `gpt-image-*` / `dall-e-*` models |
| `GEMINI_API_KEY` | Google | Primary key for `gemini-*` / `imagen-*` (fallback: `GOOGLE_AI_API_KEY`, `GEMINI_API_KEY_BACKUP`) |

Both scripts check environment variables first, then `~/.config/agent-skills/image.env` (`chmod 600`). Run interactive setup once if needed:

```bash
python3 scripts/generate.py --setup
```

## Quick Usage

```bash
python3 scripts/generate.py "Minimalist architectural lighthouse at dusk"
python3 scripts/generate.py "Editorial hero banner" --model gpt-image-2.6-sunburst --size 1536x1024
python3 scripts/generate.py "Botanical illustration" --model gemini-nano-banana-3 --aspect-ratio 3:4 --image-size 2K
python3 scripts/generate.py "Product shot" --model gemini-nano-banana-3 --aspect-ratio 16:9 --image-size 4K --out ./hero.png
```

Preview the output safely with an OS/display guard (never run `open -a` blindly on headless servers):

```bash
if [ "$(uname -s)" = "Darwin" ]; then
  open ./hero.png
elif [ -n "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ] && command -v xdg-open >/dev/null 2>&1; then
  xdg-open ./hero.png
else
  echo "Saved image at ./hero.png"
fi
```

## Providers & Models

| Provider | Prefix | Model ID | Notes |
|---|---|---|---|
| OpenAI | `gpt-image-*` | `gpt-image-2.6-sunburst` (default) | `--size` WxH (divisible by 16, aspect 1:3–3:1) |
| OpenAI | `gpt-image-*` | `gpt-image-2.5-sunburst`, `gpt-image-2.5-flare`, `gpt-image-2` | Previous OpenAI image tiers |
| Google | `gemini-*` | `gemini-nano-banana-3` | `--aspect-ratio` (`1:1`, `2:3`, `3:4`, `4:3`, `3:2`, `16:9`, `9:16`), `--image-size` (`1K`, `2K`, `4K`); native unstacking, alpha PNG, SVG |
| Google | `gemini-*` | `gemini-nano-banana-2.1`, `gemini-3.1-flash-image`, `gemini-3-pro-image` | Earlier/flash image tiers |

Any `gpt-image-*`, `dall-e-*`, `gemini-*`, or `imagen-*` model ID routes automatically by prefix.

## Nano Banana 3 Asset Kit (`scripts/nb3.py`)

```bash
# Split flat photo into alpha PNG foreground + infilled background (verifies alpha + pixel alignment)
python3 scripts/nb3.py unstack photo.webp --out-dir ./layers --size 4K

# Multi-reference subject consistency (1-4 reference images)
python3 scripts/nb3.py multi-ref angle1.png angle2.png --prompt "..." --out scene.png --size 2K

# In-place text localization preserving layout and brand hex colors
python3 scripts/nb3.py localize infographic-en.png --lang ja --out infographic-ja.png --size 2K

# Editable vector SVG output
python3 scripts/nb3.py svg "3-step workflow diagram in #0891b2 and #1e3a5f" --out diagram.svg
```

## Gotchas

- **Metered billing applies per API call:** Confirm before running batch loops or generating many high-resolution (`4K`) variants.
- **Provider flag split:** OpenAI models read `--size` (`1024x1024`), whereas Gemini models read `--aspect-ratio` and `--image-size`.
- **Headless safety:** Always guard `open` / `xdg-open` with an OS and display check; on headless Linux or CI, return the saved path instead.
- **Never hardcode or echo API keys:** Keep secrets in shell env or `~/.config/agent-skills/image.env` (`chmod 600`).
- **Google SynthID watermark:** Gemini-generated images include an invisible SynthID watermark.
