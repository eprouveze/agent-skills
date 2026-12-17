---
name: medium-reader
description: "Fetch or search Medium articles (including member-only stories) as clean Markdown via an isolated Chrome profile. Use on any medium.com URL, 'read this Medium article', 'search Medium for X', or a Medium 403."
allowed-tools: Bash, Read, Write
user-invocable: true
metadata:
  version: "1.1.0"
  author: Emmanuel Prouveze
  argument-hint: "<medium-url | search query>"
---

# Medium Reader

Fetch full Medium articles (including member-only stories) and search Medium as clean Markdown using a **dedicated, isolated Chrome profile** stored outside the skill directory at `~/.config/agent-skills/medium-profile` (override with `MEDIUM_PROFILE_DIR`). Works across Claude Code, Codex CLI, and Antigravity (`agy </dev/null`).

## Why This Exists

Plain `curl` or generic HTTP fetches against Medium return **HTTP 403** (Cloudflare bot protection) or a truncated preview. This skill drives a real Google Chrome instance via `patchright` with your saved session so articles extract cleanly as Markdown.

## Setup (One-Time)

### 1. Bootstrap the Python environment

Idempotent — run whenever `.venv` is missing or a script reports `ModuleNotFoundError`:

```bash
bash scripts/setup.sh
```

`patchright` drives the real **Google Chrome** binary (`channel="chrome"`), not bundled Chromium (which Cloudflare flags), so Google Chrome must be installed on your machine.

### 2. Sign into Medium

Run when `scripts/login.py --status` reports `not_logged_in`:

```bash
. .venv/bin/activate
python scripts/login.py
```

A Chrome window opens using `~/.config/agent-skills/medium-profile` (mode `0700`, isolated from your daily browser). Sign into Medium and leave the window on the signed-in homepage; `login.py` detects authentication automatically, flushes cookies, and closes the browser.

Check login status anytime:

```bash
. .venv/bin/activate && python scripts/login.py --status
```

## Usage

Activate the local virtualenv first (`. .venv/bin/activate`):

```bash
# Search Medium (title, author/publication, snippet, URL, member flag)
python scripts/search.py "claude code agents" --limit 15
python scripts/search.py "<query>" --json --out /tmp/hits.json

# Fetch an article to stdout or a file
python scripts/fetch.py "https://medium.com/@author/article-slug"
python scripts/fetch.py "<url>" --out /tmp/article.md [--html] [--no-images]
```

**Options (`fetch.py`):**
- `--out FILE` — write Markdown to a file (prints summary instead of stdout)
- `--html` — also save raw `<article>` HTML beside `--out`
- `--no-images` — strip images from Markdown output
- `--keep-open` — keep Chrome open after extraction (debugging)
- `--headless` — attempt headless mode (usually blocked by Cloudflare)

## Exit Codes

- `0` — success
- `2` — not logged in or article still gated -> run `python scripts/login.py`
- `3` — navigation, Cloudflare, or extraction error

## Gotchas

- **Real Google Chrome is required:** Bundled Playwright Chromium fails Cloudflare checks (`channel="chrome"` requires Google Chrome installed).
- **Do not run concurrent profile sessions:** Chrome locks `MEDIUM_PROFILE_DIR` (`SingletonLock`). Close any active `login.py` / `fetch.py` window before starting another run.
- **Headed launch clears Cloudflare:** Running `--headless` commonly stalls on "Just a moment..."; keep default headed mode (optionally set `MEDIUM_WINDOW_POS=x,y` if you want it off your primary workspace).
- **Keep session cookies private:** `~/.config/agent-skills/medium-profile` contains active Medium session tokens — never copy or commit it into a repository.
