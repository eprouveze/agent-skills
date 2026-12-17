---
name: youtube
description: "Fetch a YouTube video's transcript and metadata as clean Markdown via yt-dlp. Use on 'youtube', 'summarize this video', 'what does this video say', or a pasted youtube.com/youtu.be link. Supports --timed for timestamps."
allowed-tools: Bash, Read, Write
user-invocable: true
effort: low
metadata:
  author: Emmanuel Prouveze
  version: "1.1.0"
  last-updated: "2026-12-17"
  last-consolidated: "2026-12-17"
  argument-hint: <youtube-url-or-id> [lang] [--raw|--timed]
---

# /youtube — YouTube Transcript & Video Digest

Fetch a YouTube video's metadata, description, and caption track as clean Markdown using `yt-dlp` via `<skill-dir>/scripts/youtube-transcript.sh` (manual captions preferred with automatic fallback — never hand-scrape transcript panels or public proxy sites).

## Prerequisites

- `yt-dlp` (`brew install yt-dlp` or `pipx install yt-dlp`)
- `jq` and `python3`

## Usage

Run from this skill's directory (or invoke via its installed path, e.g. `~/.claude/skills/youtube/scripts/youtube-transcript.sh` or `.agents/skills/youtube/scripts/youtube-transcript.sh`):

```bash
bash scripts/youtube-transcript.sh <url-or-id> [lang] [--raw|--timed]
```

- `url-or-id`: Full `youtube.com/watch?v=...`, `youtu.be/...`, or bare 11-character video ID.
- `lang`: Preferred subtitle language code (default: `en`). Falls back to the video's original-language track if missing (`YT_NO_LANG_FALLBACK=1` disables fallback), and never substitutes `en` when a non-`en` language is requested.
- `--raw`: Flowing text without timestamps (default).
- `--timed`: Inserts `[mm:ss]` timestamps roughly every 30 seconds (best for citing moments).

### Signed-In / Cookie Support (Optional, For Rate Limits)

If anonymous `yt-dlp` hits HTTP 429 or datacenter bot checks, supply cookies:
- Cookie file (recommended for SSH/headless sessions where browser keychains are locked): `YT_COOKIES_FILE=~/.config/yt-dlp/youtube-cookies.txt`
- Local desktop browser cookies: `YT_COOKIES_FROM_BROWSER=chrome bash scripts/youtube-transcript.sh <url>`

## Exit Codes

- `0`: Success (Markdown printed to stdout)
- `2`: No captions/subtitles available in any language
- `3`: `yt-dlp` fetch, throttle, or bot-check error
- `4`: Bad usage

## Workflow & Gotchas

1. Run `bash scripts/youtube-transcript.sh <url>` (`--timed` for jump links; redirect long outputs to a temp file and read it).
2. Summarize the core thesis, concrete takeaways, linked repos/docs from `## Description`, and any claims worth verifying.
3. **Never pass `--sub-langs "all"`** (trips YouTube HTTP 429); pace serial batch calls (~3s between runs).
4. **Never invent timestamps or quotes** not present in the fetched transcript, and verify exact proper nouns/numbers when captions are auto-generated.
