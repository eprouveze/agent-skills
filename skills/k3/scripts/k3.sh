#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# /k3 wrapper — Kimi K3 second opinion (Kimi CLI or Moonshot API).
#
# Usage:
#   k3.sh --help
#   k3.sh --setup
#   k3.sh <prompt-file> [repo-dir]
#
# Auto-loads ~/.config/agent-skills/k3.env if present.
# Moonshot API note: `temperature` MUST be omitted (K3 server-fixes it at 1;
# sending any temperature value triggers HTTP 400).

set -uo pipefail

CONFIG_FILE="${HOME}/.config/agent-skills/k3.env"
if [[ -f "$CONFIG_FILE" ]]; then
  # shellcheck disable=SC1090
  set -a; source "$CONFIG_FILE"; set +a
fi

usage() {
  cat <<'EOF'
k3.sh — Kimi K3 second opinion wrapper

Usage:
  k3.sh --help                  Show this help
  k3.sh --setup                 Interactive config (writes ~/.config/agent-skills/k3.env)
  k3.sh <prompt-file> [repo-dir]

Env vars (or ~/.config/agent-skills/k3.env):
  KIMI_API_KEY       Moonshot Open Platform API key
  K3_MODEL           Model ID (default: kimi-k3.1-pro)
  MOONSHOT_BASE_URL  API base URL (default: https://api.moonshot.ai/v1)
  KIMI_CLI_BIN       Optional path to kimi CLI binary
  KIMI_CODING_CMD    Optional flat-rate CLI wrapper binary
  K3_ALLOW_PREPAID   Set to 1 to bypass KIMI_CODING_CMD and allow CLI/API fallback
EOF
}

case "${1:-}" in
  --help|-h|help|"")
    usage
    exit 0
    ;;
  --setup)
    mkdir -p "${HOME}/.config/agent-skills"
    echo "Kimi K3 setup (~/.config/agent-skills/k3.env)"
    echo "==========================================="
    read -rsp "KIMI_API_KEY (from platform.moonshot.ai): " KEY_IN
    echo ""
    read -rp "K3_MODEL [kimi-k3.1-pro]: " MODEL_IN
    MODEL_IN="${MODEL_IN:-kimi-k3.1-pro}"

    umask 077
    cat > "$CONFIG_FILE" <<EOF
KIMI_API_KEY="${KEY_IN}"
K3_MODEL="${MODEL_IN}"
EOF
    chmod 600 "$CONFIG_FILE"
    echo "Wrote $CONFIG_FILE (mode 600)."
    exit 0
    ;;
esac

PROMPT_FILE="$1"
REPO_DIR="${2:-}"
MODEL="${K3_MODEL:-kimi-k3.1-pro}"

if [[ ! -f "$PROMPT_FILE" ]]; then
  echo "ERROR: prompt file not found: $PROMPT_FILE" >&2
  exit 2
fi

# 1. Optional flat-rate wrapper if explicitly configured by the user
if [[ -n "${KIMI_CODING_CMD:-}" && "${K3_ALLOW_PREPAID:-0}" != "1" ]]; then
  if [[ ! -x "$KIMI_CODING_CMD" ]]; then
    echo "ERROR: KIMI_CODING_CMD ($KIMI_CODING_CMD) is not executable; set K3_ALLOW_PREPAID=1 to fall back." >&2
    exit 5
  fi
  [[ -n "$REPO_DIR" ]] && cd "$REPO_DIR"
  TOOLS=(--tools "")
  [[ -n "$REPO_DIR" ]] && TOOLS=(--tools "Read,Grep,Glob")
  KIMI_MODEL="$MODEL" exec "$KIMI_CODING_CMD" "${TOOLS[@]}" --no-session-persistence \
    --disable-slash-commands -p "$(cat "$PROMPT_FILE")" < /dev/null
fi

# 2. Agentic kimi CLI (reads repo files directly when [repo-dir] is passed)
KIMI_BIN="${KIMI_CLI_BIN:-}"
if [[ -z "$KIMI_BIN" ]]; then
  if command -v kimi >/dev/null 2>&1; then
    KIMI_BIN="$(command -v kimi)"
  elif [[ -x "$HOME/.kimi-code/bin/kimi" ]]; then
    KIMI_BIN="$HOME/.kimi-code/bin/kimi"
  fi
fi

if [[ -n "$KIMI_BIN" && -x "$KIMI_BIN" ]]; then
  [[ -n "$REPO_DIR" ]] && cd "$REPO_DIR"
  exec "$KIMI_BIN" -m "$MODEL" -p "$(cat "$PROMPT_FILE")"
fi

# 3. Moonshot Chat Completions API fallback
echo "[k3.sh] kimi CLI not found — using Moonshot API (paste-only context)." >&2
python3 - "$PROMPT_FILE" "$MODEL" <<'PY'
import json
import os
import sys
import urllib.request

pf, model = sys.argv[1], sys.argv[2]
key = os.environ.get("KIMI_API_KEY", "").strip()
if not key:
    print(
        "ERROR: KIMI_API_KEY not found in environment or ~/.config/agent-skills/k3.env. "
        "Run 'scripts/k3.sh --setup' or export KIMI_API_KEY.",
        file=sys.stderr,
    )
    sys.exit(3)

base_url = os.environ.get("MOONSHOT_BASE_URL", "https://api.moonshot.ai/v1").rstrip("/")
with open(pf, encoding="utf-8") as f:
    prompt_text = f.read()

# CRITICAL: Do NOT include "temperature" — Kimi K3 server-fixes it at 1 and rejects any value with HTTP 400.
body = json.dumps({
    "model": model,
    "messages": [{"role": "user", "content": prompt_text}],
}).encode("utf-8")

req = urllib.request.Request(
    f"{base_url}/chat/completions",
    data=body,
    headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
)
try:
    with urllib.request.urlopen(req, timeout=1500) as r:
        data = json.load(r)
    print(data["choices"][0]["message"]["content"])
except Exception as e:
    print(f"ERROR calling Moonshot API: {e}", file=sys.stderr)
    sys.exit(4)
PY
