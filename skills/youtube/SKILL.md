---
name: youtube
description: Fetch a YouTube video's transcript and metadata as clean Markdown via yt-dlp. Trigger on '/youtube', 'summarize this video', 'what does this video say', or a pasted youtube.com / youtu.be link. Supports --timed for timestamps.
allowed-tools: Bash, Read, Write
user-invocable: true
metadata:
  version: "1.0.0"
  author: eprouveze
  argument-hint: <youtube-url-or-id> [lang] [--raw|--timed]
---

# /youtube — YouTube Transcript & Video Digest

Fetch a YouTube video's metadata, description, and caption track as clean Markdown using `yt-dlp` (no browser scraping, manual captions preferred with automatic fallback).

## Prerequisites

- `yt-dlp` (`brew install yt-dlp` or `pipx install yt-dlp`)
- `jq` and `python3`

## Usage

```bash
~/.claude/skills/youtube/scripts/youtube-transcript.sh <url-or-id> [lang] [--raw|--timed]
```

- `url-or-id`: full `youtube.com/watch?v=...`, `youtu.be/...`, or bare 11-character video ID
- `lang`: preferred subtitle language code (default: `en`). Automatically falls back to the video's original-language track if the requested language is missing (`YT_NO_LANG_FALLBACK=1` disables fallback)
- `--raw`: flowing text without timestamps (default)
- `--timed`: inserts `[mm:ss]` timestamps roughly every 30 seconds

### Signed-In / Cookie Support (Optional, For Rate Limits)

If anonymous `yt-dlp` hits HTTP 429 or bot checks on datacenter IPs, pass browser cookies or a Netscape cookie file:
- `YT_COOKIES_FROM_BROWSER=chrome ~/.claude/skills/youtube/scripts/youtube-transcript.sh <url>`
- Or `YT_COOKIES_FILE=~/.config/yt-dlp/youtube-cookies.txt`

## Exit Codes

- `0`: success (Markdown printed to stdout)
- `2`: no captions/subtitles available in any language
- `3`: `yt-dlp` fetch/throttle/bot-check error
- `4`: bad usage

## Workflow When Summarizing a Video

1. Run `youtube-transcript.sh <url>` (add `--timed` if the user wants chapter/timestamp jump links).
2. Summarize the core thesis, concrete takeaways, and any claims or tools worth verifying.
3. Never invent timestamps or quotes that are not in the fetched transcript.
