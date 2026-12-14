#!/usr/bin/env bash
# youtube-transcript.sh — fetch a YouTube transcript as clean Markdown via yt-dlp.
# Uses YouTube's own caption tracks (manual subs preferred, else auto-generated).
# Usage: youtube-transcript.sh <url-or-id> [lang] [--raw|--timed]
#   lang    : preferred caption language (default: en). Falls back to original/available track.
#   --raw   : plain text only, no timestamps (default)
#   --timed : keep [mm:ss] timestamps every ~30s
# Prints Markdown to stdout: title/uploader/duration header + description + transcript body.
# Exit: 0 ok · 2 no captions available · 3 fetch/parse error · 4 bad usage
set -euo pipefail
export PATH="/opt/homebrew/bin:/opt/homebrew/sbin:/usr/local/bin:$PATH"

ARG="${1:-}"; LANG_PREF="en"; MODE="raw"
[ -z "$ARG" ] && { echo "usage: youtube-transcript.sh <url-or-id> [lang] [--raw|--timed]" >&2; exit 4; }
shift || true
for a in "$@"; do
  case "$a" in
    --raw) MODE="raw" ;; --timed) MODE="timed" ;;
    --*) echo "unknown flag: $a" >&2; exit 4 ;;
    *) LANG_PREF="$a" ;;
  esac
done

case "$ARG" in
  http*://*) URL="$ARG" ;;
  *) if [[ "$ARG" =~ ^[A-Za-z0-9_-]{11}$ ]]; then URL="https://www.youtube.com/watch?v=$ARG"; else URL="$ARG"; fi ;;
esac

WORK="$(mktemp -d "${TMPDIR:-/tmp}/yttr.XXXXXX")"
trap 'rm -rf "$WORK"' EXIT

COOKIE_FILE="${YT_COOKIES_FILE:-$HOME/.config/yt-dlp/youtube-cookies.txt}"
COOKIE_ARGS=()
if [ -n "${YT_COOKIES_FROM_BROWSER:-}" ]; then
  COOKIE_ARGS=(--cookies-from-browser "$YT_COOKIES_FROM_BROWSER")
elif [ -s "$COOKIE_FILE" ]; then
  COOKIE_ARGS=(--cookies "$COOKIE_FILE")
fi

fetch() {
  local sub_langs="${LANG_PREF},${LANG_PREF}.*"
  [ "$LANG_PREF" = "en" ] && sub_langs="en,en.*"
  local client_args=()
  [ -n "${1:-}" ] && client_args=(--extractor-args "youtube:player_client=$1")
  yt-dlp --skip-download --write-subs --write-auto-subs \
      --sub-langs "$sub_langs" \
      --sub-format json3 \
      ${client_args[@]+"${client_args[@]}"} ${COOKIE_ARGS[@]+"${COOKIE_ARGS[@]}"} \
      --sleep-requests 1 --retries 5 --retry-sleep 3 \
      --write-info-json --no-warnings \
      -o "$WORK/vid.%(ext)s" "$URL" >/dev/null 2>"$WORK/err.log"
}
have_subs() { ls "$WORK"/*.json3 >/dev/null 2>&1; }

if ! fetch "visionos,web"; then
  if grep -q "429" "$WORK/err.log"; then
    sleep 8; rm -f "$WORK"/*.json3 2>/dev/null || true
    fetch "visionos,web" || true
  fi
fi
if ! have_subs; then
  rm -f "$WORK"/*.json3 2>/dev/null || true
  fetch "" || true
fi
if ! have_subs && grep -q "429" "$WORK/err.log"; then
  echo "yt-dlp failed (throttled):" >&2; tail -3 "$WORK/err.log" >&2; exit 3
fi

if grep -qi "cookies are no longer valid" "$WORK/err.log"; then
  echo "WARNING: YouTube rejected cookies in $COOKIE_FILE; this fetch ran anonymously." >&2
fi
INFO="$(ls "$WORK"/*.info.json 2>/dev/null | head -1 || true)"
SUB="$(ls "$WORK"/*.json3 2>/dev/null | head -1 || true)"
if [ -z "$SUB" ] && grep -qiE "confirm you.?re not a bot|sign in to confirm" "$WORK/err.log"; then
  echo "yt-dlp blocked by YouTube bot check. Run from a residential IP or set YT_COOKIES_FROM_BROWSER." >&2
  exit 3
fi
if [ -z "$SUB" ] && [ -z "$INFO" ]; then
  echo "yt-dlp failed before reading the video:" >&2; tail -3 "$WORK/err.log" >&2; exit 3
fi
if [ -z "$SUB" ] && [ -n "$INFO" ] && [ -z "${YT_NO_LANG_FALLBACK:-}" ]; then
  ALT="$(jq -r --arg want "$LANG_PREF" '
    [(.automatic_captions // {} | keys[] | select(endswith("-orig")) | sub("-orig$"; "")),
     (.language // empty),
     (.subtitles // {} | keys[] | select(. != "live_chat"))]
    | map(select(. != $want and (startswith($want + "-") | not))) | .[0] // empty' "$INFO")"
  if [ -n "$ALT" ]; then
    echo "No '$LANG_PREF' captions; fetching the '$ALT' track instead." >&2
    LANG_PREF="$ALT"; rm -f "$WORK"/*.json3 2>/dev/null || true
    fetch "" || true
    SUB="$(ls "$WORK"/*.json3 2>/dev/null | head -1 || true)"
  fi
fi
[ -z "$SUB" ] && { echo "No captions/subtitles in any language for this video." >&2; exit 2; }

TITLE="?"; UPLOADER="?"; DUR="?"; DESC=""
if [ -n "$INFO" ]; then
  TITLE="$(jq -r '.title // "?"' "$INFO")"
  UPLOADER="$(jq -r '.uploader // .channel // "?"' "$INFO")"
  DUR="$(jq -r '.duration_string // (.duration|tostring) // "?"' "$INFO")"
  DESC="$(jq -r '.description // empty' "$INFO")"
fi

echo "# $TITLE"
echo
echo "**$UPLOADER** · ${DUR} · captions: ${LANG_PREF} · [$URL]($URL)"
echo

if [ -n "$DESC" ]; then
  echo "## Description"
  echo
  echo "$DESC"
  echo
  echo "---"
  echo
fi

echo "## Transcript"
echo

MODE="$MODE" python3 - "$SUB" <<'PY'
import json, sys, os, re
mode = os.environ.get("MODE", "raw")
data = json.load(open(sys.argv[1]))
def ts(ms):
    s = int(ms // 1000); return f"[{s//60:02d}:{s%60:02d}]"
lines, last_stamp = [], -999
for ev in data.get("events", []):
    segs = ev.get("segs") or []
    text = "".join(s.get("utf8", "") for s in segs).replace("\n", " ").strip()
    if not text: continue
    start = ev.get("tStartMs", 0)
    if mode == "timed" and (start - last_stamp) >= 30000:
        lines.append(f"\n{ts(start)} {text}"); last_stamp = start
    else:
        lines.append(text)
out = " ".join(l for l in lines).strip()
out = re.sub(r'[ \t]{2,}', ' ', out)
print(out)
PY
